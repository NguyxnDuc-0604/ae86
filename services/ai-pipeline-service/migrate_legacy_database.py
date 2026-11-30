"""One-time import from the old SQLite file into an EMPTY SQL Server database.

SQLite is only a read-only migration source. The application never uses it as a
runtime fallback. A consistent backup is made before importing any records.
"""
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid

from sqlalchemy import JSON, DateTime, inspect
from app.db.database import PROJECT_ROOT, SessionLocal
from app.db.models import (SupportedLanguage, Exhibit, ContentSource, Localization,
    AudioMedia, TourRoute, Glossary, ListeningMetric)
from app.services.languages import normalize_language
from app.services.translate_service import validate_translation, TranslationError
from app.services.tts_service import audio_duration, SpeechError

MODELS = [SupportedLanguage, Exhibit, ContentSource, Localization, AudioMedia,
          TourRoute, Glossary, ListeningMetric]


def import_sqlite(source_path):
    source = Path(source_path).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    backup_dir = PROJECT_ROOT / 'database' / 'backups'
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup = backup_dir / f'before_sqlserver_{stamp}.db'
    with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as old, sqlite3.connect(backup) as saved:
        old.backup(saved)
    with sqlite3.connect(backup) as old:
        old.row_factory = sqlite3.Row
        tables = {row[0] for row in old.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        raw = {model.__tablename__: [dict(row) for row in old.execute(f'SELECT * FROM "{model.__tablename__}"')]
               if model.__tablename__ in tables else [] for model in MODELS}

    source_texts = {row['exhibit_id']: row.get('original_text') or '' for row in raw['content_source']}
    groups = defaultdict(list)
    rejected = set()
    for row in raw['localization']:
        try:
            row['language_code'] = normalize_language(row['language_code'])
            validate_translation(source_texts.get(row['exhibit_id'], ''), row['translated_text'], row['language_code'])
        except (ValueError, TranslationError):
            rejected.add(row['id'])
        groups[(row['exhibit_id'], row['language_code'], row['content_version'])].append(row)
    remap = {}
    localizations = []
    for rows in groups.values():
        usable = [row for row in rows if row['id'] not in rejected]
        if not usable:
            continue
        chosen = max(usable, key=lambda row: (row.get('updated_at') or row.get('created_at') or '', bool(row.get('is_reviewed'))))
        localizations.append(chosen)
        for row in rows:
            if row['id'] not in rejected:
                remap[row['id']] = chosen['id']
    versions = {row['id']: row['content_version'] for row in localizations}

    report = {'backup': str(backup), 'source_rows': {name: len(rows) for name, rows in raw.items()},
              'rejected_invalid_translations': len(rejected),
              'merged_localizations': len(raw['localization']) - len(localizations) - len(rejected), 'imported_rows': {}}
    raw['localization'] = localizations
    with SessionLocal() as db, db.begin():
        if any(db.query(model).first() is not None for model in MODELS):
            raise RuntimeError('Target database is not empty. Import stopped without overwriting its data.')
        for model in MODELS:
            name = model.__tablename__
            objects = []
            for original in raw[name]:
                row = dict(original)
                if name == 'supported_language':
                    row['code'] = normalize_language(row['code'])
                elif name == 'audio_media':
                    if row['localization_id'] not in remap:
                        continue
                    row['localization_id'] = remap[row['localization_id']]
                    row['file_path'] = row.pop('file_url')
                    row['duration'] = row.pop('duration_seconds')
                    row['voice_model'] = row.pop('voice_code')
                    row['format'] = 'mp3'
                    row['content_version'] = versions[row['localization_id']]
                    path = Path(row['storage_path'])
                    if not path.is_absolute():
                        path = Path(__file__).parent / path
                    row['storage_path'] = str(path.resolve())
                    row['file_size'] = path.stat().st_size if path.is_file() else 0
                    try:
                        actual = audio_duration(str(path))
                        if abs(actual - float(row['duration'])) > 0.1:
                            row['status'] = 'outdated'
                        row['duration'] = round(actual, 2)
                    except SpeechError:
                        row['status'] = 'pending'
                elif name == 'tour_route':
                    row['name'] = row.pop('title')
                    row['estimated_duration'] = row.pop('estimated_time')
                    row['exhibits_order'] = row.pop('ordered_exhibits_json')
                elif name == 'listening_metric':
                    row['id'] = str(uuid.uuid4())
                    row['listened_at'] = row.pop('timestamp')
                    row['language_code'] = normalize_language(row['language_code'])
                values = {}
                for column in model.__table__.columns:
                    if column.name not in row:
                        continue
                    value = row[column.name]
                    if isinstance(column.type, JSON) and isinstance(value, str):
                        value = json.loads(value)
                    if isinstance(column.type, DateTime) and isinstance(value, str):
                        value = datetime.fromisoformat(value)
                        if value.tzinfo:
                            value = value.astimezone(timezone.utc).replace(tzinfo=None)
                    values[column.name] = value
                objects.append(model(**values))
            db.add_all(objects)
            db.flush()
            report['imported_rows'][name] = len(objects)
    report_path = backup_dir / f'import_sqlserver_{stamp}.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report['imported_rows'], ensure_ascii=True))
    print(f'Backup and import report: {backup_dir}')
    return report
