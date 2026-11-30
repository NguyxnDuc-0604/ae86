"""Online smoke check using public sample text only; never reads the museum DB.

Run from this directory: ../../.venv/Scripts/python.exe check_languages.py
Results and MP3s are saved under output/language-check/.
"""
import asyncio
import json
import sys
from pathlib import Path
from app.services.languages import VOICE_MAPPING
from app.services.translate_service import translate_text
from app.services.tts_service import generate_audio

SAMPLE = 'Xin chào, chào mừng bạn đến bảo tàng. Hôm nay chúng ta cùng tìm hiểu lịch sử và văn hóa Việt Nam.'
VOICE_SAMPLES = {
    'vi': 'Xin chào, chào mừng bạn đến bảo tàng.',
    'en': 'Hello, welcome to the museum.',
    'fr': 'Bonjour, bienvenue au musée.',
    'ja': 'こんにちは、博物館へようこそ。',
    'ko': '안녕하세요, 박물관에 오신 것을 환영합니다.',
    'zh': '您好，欢迎来到博物馆。',
    'de': 'Hallo, willkommen im Museum.',
    'es': 'Hola, bienvenidos al museo.',
    'it': 'Ciao, benvenuti al museo.',
    'ru': 'Здравствуйте, добро пожаловать в музей.',
    'th': 'สวัสดี ยินดีต้อนรับสู่พิพิธภัณฑ์',
    'ar': 'مرحباً، أهلاً بكم في المتحف.',
    'pt': 'Olá, bem-vindos ao museu.',
    'id': 'Halo, selamat datang di museum.',
    'km': 'សួស្តី សូមស្វាគមន៍មកកាន់សារមន្ទីរ។',
    'lo': 'ສະບາຍດີ ຍິນດີຕ້ອນຮັບສູ່ພິພິທະພັນ.',
}


async def main():
    voices_only = '--voices-only' in sys.argv
    output = Path(__file__).parent / 'output' / 'language-check'
    output.mkdir(parents=True, exist_ok=True)
    report = 'report-voices.json' if voices_only else 'report.json'
    previous = {}
    if '--retry-failed' in sys.argv and (output / report).exists():
        previous = {row['language']: row for row in json.loads((output / report).read_text(encoding='utf-8'))
                    if row.get('ok') and row.get('voice') == VOICE_MAPPING.get(row['language'])}
    semaphore = asyncio.Semaphore(3)

    async def check(lang):
        if lang in previous:
            return previous[lang]
        async with semaphore:
            row = {'language': lang, 'voice': VOICE_MAPPING[lang]}
            try:
                text = VOICE_SAMPLES[lang] if voices_only else await asyncio.to_thread(translate_text, SAMPLE, lang)
                row['translation'] = text
                path = output / f'{lang}{"-voice" if voices_only else ""}.mp3'
                await generate_audio(text, lang, str(path))
                row['bytes'] = path.stat().st_size
                row['ok'] = row['bytes'] > 0
            except Exception as exc:
                row['ok'] = False
                row['error'] = str(exc)
            print(lang, 'PASS' if row['ok'] else 'FAIL', flush=True)
            return row

    rows = await asyncio.gather(*(check(lang) for lang in VOICE_MAPPING))
    (output / report).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    passed = sum(row['ok'] for row in rows)
    print(f'{passed}/{len(rows)} languages passed', flush=True)
    if passed != len(rows):
        raise SystemExit(1)


if __name__ == '__main__':
    asyncio.run(main())
