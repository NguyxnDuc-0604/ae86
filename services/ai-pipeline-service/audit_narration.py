"""Generate and validate all bundled exhibit/language combinations.

Only built-in, unchanged sample content is sent to speech providers. The actual
local audio cache is repaired. This script does not accept private exhibit text.
"""
import asyncio
import json
from pathlib import Path
from mutagen.mp3 import MP3
from main_fastapi import (get_exhibit_audio, SessionLocal, Exhibit, ContentSource,
    Localization, AudioMedia, INITIAL_EXHIBITS, OUTPUT_DIR)
from app.services.languages import VOICE_MAPPING, valid_voice
from app.services.translate_service import validate_translation


async def main():
    # Check every source before sending any narration to external services.
    with SessionLocal() as db:
        for sample in INITIAL_EXHIBITS:
            exhibit = db.query(Exhibit).filter_by(code=sample['code']).one()
            source = db.query(ContentSource).filter_by(exhibit_id=exhibit.id).first()
            if source is None or source.original_text != sample['original_text']:
                raise RuntimeError(f"{sample['code']}: source differs from bundled sample; stopped")
    output = Path(OUTPUT_DIR) / 'language-check'
    output.mkdir(parents=True, exist_ok=True)
    report = output / 'report-exhibits.json'
    rows = []
    semaphore = asyncio.Semaphore(2)

    async def check(sample, language):
        async with semaphore:
            row = {'exhibit': sample['code'], 'language': language}
            with SessionLocal() as db:
                try:
                    result = await get_exhibit_audio(sample['code'], language, db)
                    assert result['language'] == language
                    validate_translation(sample['original_text'], result['translated_text'], language)
                    assert result['audio_file_path'].startswith('/output/')
                    path = Path(OUTPUT_DIR).parent / result['audio_file_path'].lstrip('/')
                    duration = MP3(str(path)).info.length
                    assert duration > 0
                    assert abs(result['duration_seconds'] - duration) < 0.1
                    assert abs(result['timestamps_json'][-1]['end'] - duration) < 0.1
                    loc = db.query(Localization).filter_by(exhibit_id=sample['id'],
                        language_code=language, content_version=1).first()
                    audio = db.query(AudioMedia).filter_by(localization_id=loc.id).first()
                    assert valid_voice(language, audio.voice_code)
                    row.update(ok=True, duration=round(duration, 2), bytes=path.stat().st_size,
                        voice=audio.voice_code, audio_url=result['audio_file_path'])
                except Exception as exc:
                    row.update(ok=False, error=str(exc))
            rows.append(row)
            report.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f"{len(rows):02d}/80 {sample['code']} {language}: {'PASS' if row['ok'] else 'FAIL ' + row['error']}", flush=True)

    await asyncio.gather(*(check(sample, language)
        for sample in INITIAL_EXHIBITS for language in VOICE_MAPPING))
    failures = [row for row in rows if not row['ok']]
    print(f'{len(rows) - len(failures)}/{len(rows)} combinations passed', flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    asyncio.run(main())
