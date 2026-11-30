import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
import requests

from app.services.languages import VOICE_MAPPING, VOICE_ALTERNATIVES, normalize_language, valid_voice
from app.services.translate_service import translate_text, TranslationError, validate_translation, _chunks
from app.services.tts_service import generate_audio, AudioResult, audio_duration, SpeechError

SOURCE = 'Xin chào, chào mừng bạn đến bảo tàng lịch sử Việt Nam.'


class TranslationTests(unittest.TestCase):
    def test_outage_never_returns_vietnamese_for_foreign_languages(self):
        with patch('app.services.translate_service.GoogleTranslator') as translator, \
                patch('app.services.translate_service.requests.get', side_effect=requests.Timeout):
            translator.return_value.translate.side_effect = RuntimeError('unavailable')
            for lang in VOICE_MAPPING:
                if lang != 'vi':
                    with self.subTest(language=lang), self.assertRaises(TranslationError):
                        translate_text(SOURCE, lang)

    def test_unchanged_or_accent_stripped_translation_is_rejected(self):
        from app.services.translate_service import _fold
        for text in [SOURCE, _fold(SOURCE), '']:
            with self.subTest(text=text), self.assertRaises(TranslationError):
                validate_translation(SOURCE, text, 'en')

    def test_fallback_is_validated_before_glossary(self):
        response = unittest.mock.Mock()
        response.json.return_value = [[[SOURCE, SOURCE]]]
        with patch('app.services.translate_service.GoogleTranslator') as translator, \
                patch('app.services.translate_service.requests.get', return_value=response):
            translator.return_value.translate.return_value = SOURCE
            with self.assertRaises(TranslationError):
                translate_text(SOURCE, 'en')

    def test_vi_and_chinese_aliases(self):
        self.assertEqual(translate_text(SOURCE, 'vi'), SOURCE)
        for alias in ['zh', 'zh-CN', 'ZH-cn', ' zh-Hans ']:
            self.assertEqual(normalize_language(alias), 'zh')
        with self.assertRaises(ValueError):
            normalize_language('unknown')

    def test_long_text_preserves_word_boundaries(self):
        source = ' '.join(['Xin chào bảo tàng.'] * 500)
        chunks = list(_chunks(source))
        self.assertEqual(' '.join(chunks), source)
        self.assertTrue(all(len(chunk) <= 3500 for chunk in chunks))


class AudioTests(unittest.IsolatedAsyncioTestCase):
    async def test_each_language_uses_its_own_voice(self):
        async def save(path):
            Path(path).write_bytes(b'ID3-test-audio')
        with tempfile.TemporaryDirectory() as temp, \
                patch('app.services.tts_service.edge_tts.Communicate') as communicate, \
                patch('app.services.tts_service.gTTS') as google, \
                patch('app.services.tts_service.audio_duration', return_value=2.5):
            communicate.return_value.save = AsyncMock(side_effect=save)
            google.return_value.save.side_effect = lambda path: Path(path).write_bytes(b'google audio')
            for lang, voice in VOICE_MAPPING.items():
                with self.subTest(language=lang):
                    path = str(Path(temp) / f'{lang}.mp3')
                    result = await generate_audio('Sample', lang, path)
                    self.assertTrue(valid_voice(lang, result.voice_code))
                    if lang != 'km':
                        communicate.assert_called_with('Sample', voice, connect_timeout=10, receive_timeout=15, max_retries=0)
                    else:
                        self.assertEqual(result.voice_code, 'gtts:km')
                    self.assertGreater(Path(path).stat().st_size, 0)
            await generate_audio('Sample', 'zh-CN', str(Path(temp) / 'alias.mp3'))
            communicate.assert_called_with('Sample', VOICE_MAPPING['zh'], connect_timeout=10, receive_timeout=15, max_retries=0)

    async def test_empty_or_failed_audio_preserves_existing_good_file(self):
        for fail in [False, True]:
            async def save(path):
                Path(path).write_bytes(b'')
                if fail:
                    raise RuntimeError('speech unavailable')
            with tempfile.TemporaryDirectory() as temp, \
                    patch('app.services.tts_service.edge_tts.Communicate') as communicate, \
                    patch('app.services.tts_service.gTTS') as google:
                google.return_value.save.side_effect = RuntimeError('unavailable')
                path = Path(temp) / 'audio.mp3'
                path.write_bytes(b'good audio')
                communicate.return_value.save = AsyncMock(side_effect=save)
                with self.assertRaises(RuntimeError):
                    await generate_audio('Sample', 'en', str(path))
                self.assertEqual(path.read_bytes(), b'good audio')
                self.assertEqual(list(Path(temp).iterdir()), [path])

    async def test_second_voice_is_same_language_and_recorded(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch('app.services.tts_service.edge_tts.Communicate') as communicate, \
                patch('app.services.tts_service.audio_duration', return_value=3.0):
            async def save(path):
                if communicate.call_args.args[1] == VOICE_MAPPING['lo']:
                    raise RuntimeError('upstream unavailable')
                Path(path).write_bytes(b'valid audio')
            communicate.return_value.save = AsyncMock(side_effect=save)
            result = await generate_audio('Sample', 'lo', str(Path(temp) / 'lo.mp3'))
            self.assertEqual(result.voice_code, VOICE_ALTERNATIVES['lo'])

    async def test_nonempty_corrupt_audio_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'broken.mp3'
            path.write_bytes(b'not an MP3 despite having content')
            with self.assertRaises(SpeechError):
                audio_duration(str(path))

    async def test_lao_offline_fallback_after_both_online_voices_fail(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch('app.services.tts_service.edge_tts.Communicate') as communicate, \
                patch('app.services.tts_service.local_lao_available', return_value=True), \
                patch('app.services.tts_service.save_lao_audio') as offline, \
                patch('app.services.tts_service.audio_duration', return_value=12.0):
            communicate.return_value.save = AsyncMock(side_effect=RuntimeError('provider down'))
            offline.side_effect = lambda text, path: Path(path).write_bytes(b'local lao speech')
            path = Path(temp) / 'lo.mp3'
            result = await generate_audio('Lao sample', 'lo', str(path))
            self.assertEqual(result.voice_code, 'mms:lo')
            self.assertEqual(result.duration_seconds, 12.0)
            self.assertEqual(path.read_bytes(), b'local lao speech')
            self.assertEqual(communicate.call_count, 2)
            offline.assert_called_once()
            self.assertTrue(valid_voice('lo', result.voice_code))
            self.assertFalse(valid_voice('en', result.voice_code))

    async def test_failed_offline_fallback_preserves_last_good_audio(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch('app.services.tts_service.edge_tts.Communicate') as communicate, \
                patch('app.services.tts_service.local_lao_available', return_value=True), \
                patch('app.services.tts_service.save_lao_audio', side_effect=RuntimeError('model unavailable')):
            communicate.return_value.save = AsyncMock(side_effect=RuntimeError('provider down'))
            path = Path(temp) / 'lo.mp3'
            path.write_bytes(b'previous good speech')
            with self.assertRaises(SpeechError):
                await generate_audio('Lao sample', 'lo', str(path))
            self.assertEqual(path.read_bytes(), b'previous good speech')
            self.assertEqual(list(Path(temp).iterdir()), [path])


class RouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import main_fastapi as api
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        self.api = api
        self.temp = tempfile.TemporaryDirectory()
        self.output_patch = patch.object(api, 'OUTPUT_DIR', self.temp.name)
        self.output_patch.start()
        self.engine = create_engine('sqlite:///:memory:')
        api.Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = api.INITIAL_EXHIBITS[0]
        item = self.source
        self.db.add(api.Exhibit(id=item['id'], code=item['code'], title=item['title'],
            title_en=item['title_en'], room_id=item['room_id'], content_version=1, is_published=True))
        self.db.add(api.ContentSource(exhibit_id=item['id'], original_text=item['original_text']))
        self.db.commit()
        api.TRANSLATION_CACHE.clear()

    async def asyncTearDown(self):
        self.db.close()
        self.engine.dispose()
        self.api.TRANSLATION_CACHE.clear()
        self.api.AUDIO_LOCKS.clear()
        self.output_patch.stop()
        self.temp.cleanup()

    async def fake_audio(self, text, language, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(b'fake test audio')
        return AudioResult(path, VOICE_MAPPING[language], 4.0)

    async def test_corrupt_reviewed_translation_and_old_mp3_are_regenerated(self):
        api = self.api
        item = self.source
        loc = api.Localization(exhibit_id=item['id'], language_code='en',
            translated_title=item['title'], translated_text=item['original_text'],
            content_version=1, is_reviewed=True)
        self.db.add(loc)
        self.db.flush()
        with tempfile.TemporaryDirectory() as temp:
            old = Path(temp) / 'old.mp3'
            old.write_bytes(b'bad cached speech')
            self.db.add(api.AudioMedia(localization_id=loc.id,
                file_url='/output/old.mp3', storage_path=str(old), voice_code=VOICE_MAPPING['en']))
            self.db.commit()
            with patch.object(api, 'translate_text', side_effect=AssertionError('should use seed')), \
                    patch.object(api, 'generate_audio', new_callable=AsyncMock, side_effect=self.fake_audio) as generate:
                result = await api.get_exhibit_audio(item['code'], 'en', self.db)
            expected = next(t['text'] for seed in api.MULTILINGUAL_SEEDS
                if seed['exhibit_code'] == item['code'] for t in seed['translations'] if t['lang'] == 'en')
            self.assertEqual(result['translated_text'], expected)
            self.assertRegex(result['audio_file_path'], r'_tts3_[0-9a-f]+\.mp3$')
            self.assertEqual(generate.call_args.args[0], expected)
            self.assertEqual(loc.translated_text, expected)

    async def test_translation_outage_does_not_generate_or_store_wrong_speech(self):
        api = self.api
        source = self.db.query(api.ContentSource).first()
        source.original_text = SOURCE  # Edited content must use live translation, not sample text.
        self.db.commit()
        with patch.object(api, 'translate_text', side_effect=TranslationError('offline')), \
                patch.object(api, 'generate_audio', new_callable=AsyncMock) as generate:
            with self.assertRaises(api.HTTPException) as error:
                await api.get_exhibit_audio(self.source['code'], 'lo', self.db)
        self.assertEqual(error.exception.status_code, 502)
        generate.assert_not_called()
        self.assertEqual(self.db.query(api.Localization).count(), 0)

    async def test_translation_tool_route_for_every_language(self):
        api = self.api
        for language in VOICE_MAPPING:
            with self.subTest(language=language), \
                    patch.object(api, 'translate_text', return_value='Translated sample') as translate, \
                    patch.object(api, 'generate_audio', new_callable=AsyncMock, side_effect=self.fake_audio) as generate:
                with tempfile.TemporaryDirectory() as temp, patch.object(api, 'OUTPUT_DIR', temp):
                    result = await api.process_translation_and_tts(api.TranslationRequest(
                        task_id='test', exhibit_id='test', original_text=SOURCE,
                        target_languages=[language]), self.db)
                translate.assert_called_once_with(SOURCE, language)
                self.assertEqual(generate.call_args.args[1], language)
                self.assertEqual(result['results'][0]['language'], language)

    async def test_cached_duration_must_match_actual_mp3(self):
        with patch.object(self.api, 'audio_duration', return_value=4.0):
            self.assertTrue(self.api._valid_cached_audio('sample.mp3', SOURCE, 'English narration', 'en', 4.0))
            self.assertFalse(self.api._valid_cached_audio('sample.mp3', SOURCE, 'English narration', 'en', 9.0))

    async def test_independent_generations_keep_separate_audio_files(self):
        api = self.api
        exhibit = self.db.query(api.Exhibit).first()
        async def slow_audio(text, language, path):
            await asyncio.sleep(0.01)
            return await self.fake_audio(text, language, path)
        with patch.object(api, 'generate_audio', new_callable=AsyncMock, side_effect=slow_audio):
            first, second = await asyncio.gather(
                api._build_exhibit_audio(exhibit, 'en', self.source['original_text'], 'test_tts3', self.db),
                api._build_exhibit_audio(exhibit, 'en', self.source['original_text'], 'test_tts3', self.db))
        self.assertNotEqual(first['audio_file_path'], second['audio_file_path'])
        self.assertEqual(len(list(Path(self.temp.name).rglob('*.mp3'))), 2)
        self.assertEqual(self.db.query(api.Localization).count(), 1)


if __name__ == '__main__':
    unittest.main()
