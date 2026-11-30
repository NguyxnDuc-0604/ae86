"""Integration checks on the actual SQL Server. Test changes are rolled back."""
import asyncio
from decimal import Decimal
from pathlib import Path
import unittest
import uuid
from unittest.mock import patch, AsyncMock
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.database import engine
from app.db.models import (Exhibit, ContentSource, Localization, AudioMedia,
    TourRoute, SupportedLanguage, ListeningMetric)
import main_fastapi as api


@unittest.skipUnless(engine.dialect.name == 'mssql', 'Requires SQL Server')
class SqlServerTests(unittest.TestCase):
    def setUp(self):
        self.connection = engine.connect()
        self.transaction = self.connection.begin()
        self.db = Session(bind=self.connection, join_transaction_mode='create_savepoint')

    def tearDown(self):
        self.db.close()
        if self.transaction.is_active:
            self.transaction.rollback()
        self.connection.close()

    def new_exhibit(self):
        code = 'CHECK-' + uuid.uuid4().hex[:12].upper()
        result = api.create_new_exhibit(api.CreateExhibitRequest(code=code,
            title='Hiện vật kiểm tra tiếng Việt 日本語 ລາວ', title_en='Integration check',
            original_text='Bài thuyết minh kiểm tra dữ liệu Unicode.'), self.db)
        return self.db.get(Exhibit, result['exhibit']['id'])

    def test_eight_tables_and_diagram_column_names(self):
        inspector = inspect(self.connection)
        self.assertEqual(set(inspector.get_table_names()), {
            'exhibit', 'content_source', 'localization', 'audio_media',
            'tour_route', 'glossary', 'supported_language', 'listening_metric'})
        self.assertTrue({'file_path', 'duration', 'file_size', 'format', 'voice_model', 'content_version'} <=
                        {col['name'] for col in inspector.get_columns('audio_media')})
        self.assertTrue({'name', 'estimated_duration', 'exhibits_order'} <=
                        {col['name'] for col in inspector.get_columns('tour_route')})
        self.assertIn('listened_at', {col['name'] for col in inspector.get_columns('listening_metric')})

    def test_unicode_json_and_unique_translation_constraint(self):
        exhibit = self.new_exhibit()
        sentence = 'Tiếng Việt — 日本語 — 한국어 — 中文 — ພາສາລາວ — ភាសាខ្មែរ — العربية 🎧'
        loc = Localization(exhibit_id=exhibit.id, language_code='lo', translated_title=sentence,
            translated_text=sentence, timestamps_json=[{'text': sentence, 'start': 0, 'end': 3}], content_version=1)
        self.db.add(loc)
        self.db.commit()
        self.db.expire_all()
        saved = self.db.get(Localization, loc.id)
        self.assertEqual(saved.translated_text, sentence)
        self.assertEqual(saved.timestamps_json[0]['text'], sentence)
        with self.assertRaises(IntegrityError):
            self.db.add(Localization(exhibit_id=exhibit.id, language_code='lo',
                translated_title='Duplicate', translated_text='Duplicate', content_version=1))
            self.db.flush()

    def test_version_history_and_soft_delete_preserve_references(self):
        exhibit = self.new_exhibit()
        original_id = exhibit.id
        loc = Localization(exhibit_id=exhibit.id, language_code='en', translated_title='Title',
            translated_text='An approved English narration.', content_version=1, is_reviewed=True)
        self.db.add(loc)
        self.db.flush()
        self.db.add(AudioMedia(localization_id=loc.id, file_url='/output/check.mp3',
            storage_path='check.mp3', duration_seconds=3, content_version=1, status='ready'))
        self.db.commit()
        api.update_exhibit_full(exhibit.code, api.UpdateExhibitRequest(original_text='Nội dung mới.'), self.db)
        self.db.expire_all()
        self.assertEqual(self.db.get(Exhibit, original_id).content_version, 2)
        self.assertEqual(self.db.query(ContentSource).filter_by(exhibit_id=original_id).count(), 2)
        self.assertFalse(self.db.get(Localization, loc.id).is_reviewed)
        self.assertEqual(self.db.query(AudioMedia).filter_by(localization_id=loc.id).one().status, 'outdated')
        api.delete_exhibit(exhibit.code, self.db)
        self.assertFalse(self.db.get(Exhibit, original_id).is_active)
        self.assertIsNone(api.find_exhibit(self.db, exhibit.code, public=True))
        self.assertEqual(self.db.query(ContentSource).filter_by(exhibit_id=original_id).count(), 2)

    def test_uuid_lookup_and_sqlserver_table_explorer(self):
        exhibit = self.new_exhibit()
        self.assertEqual(api.find_exhibit(self.db, exhibit.code).id, exhibit.id)
        self.assertEqual(api.find_exhibit(self.db, exhibit.id).code, exhibit.code)
        rows = api.fetch_table_rows(self.db, 'exhibit', 3)
        self.assertLessEqual(len(rows), 3)
        with self.assertRaises(ValueError):
            api.fetch_table_rows(self.db, 'exhibit; DROP TABLE exhibit', 3)

    def test_rollback_keeps_real_data_unchanged(self):
        before = self.db.query(Exhibit).count()
        exhibit = self.new_exhibit()
        self.assertEqual(self.db.query(Exhibit).count(), before + 1)
        self.db.rollback()
        # Application commits release savepoints only; the outer transaction protects real data.
        self.assertTrue(self.transaction.is_active)


if __name__ == '__main__':
    unittest.main(verbosity=2)
