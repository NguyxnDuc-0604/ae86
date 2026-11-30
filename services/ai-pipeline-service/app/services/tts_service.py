"""Create validated MP3s, using only voices in the requested language."""
import asyncio
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import uuid

import edge_tts
from gtts import gTTS
from gtts.lang import tts_langs
from mutagen.mp3 import MP3
from app.services.languages import VOICE_MAPPING, VOICE_ALTERNATIVES, normalize_language
from app.services.lao_voice import local_lao_available, save_lao_audio

logger = logging.getLogger(__name__)


class SpeechError(RuntimeError):
    pass


@dataclass
class AudioResult:
    path: str
    voice_code: str
    duration_seconds: float


def audio_duration(path: str) -> float:
    try:
        duration = MP3(path).info.length
        if duration <= 0:
            raise ValueError('Empty audio')
        return duration
    except Exception as exc:
        raise SpeechError('Tệp MP3 không hợp lệ hoặc chưa tạo xong.') from exc


async def generate_audio(text: str, target_lang: str, output_path: str) -> AudioResult:
    language = normalize_language(target_lang)
    if not text or not text.strip():
        raise SpeechError('Không có nội dung để đọc.')
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    voices = [VOICE_MAPPING[language]]
    if language in VOICE_ALTERNATIVES:
        voices.append(VOICE_ALTERNATIVES[language])
    # Khmer Edge voices currently fail upstream; the working same-language service is first.
    providers = ([f'gtts:{language}'] + voices if language == 'km' else
                 voices + ([f'gtts:{language}'] if language in tts_langs() else []))
    if language == 'lo' and local_lao_available():
        providers.append('mms:lo')
    for voice in providers:
        temp_path = output_path + '.' + uuid.uuid4().hex + '.tmp'
        try:
            if voice == 'mms:lo':
                await asyncio.to_thread(save_lao_audio, text, temp_path)
            elif voice.startswith('gtts:'):
                def save_google():
                    gTTS(text=text, lang=language, timeout=(10, 25)).save(temp_path)
                await asyncio.to_thread(save_google)
            else:
                communicate = edge_tts.Communicate(text, voice, connect_timeout=10,
                    receive_timeout=15, max_retries=0)
                await asyncio.wait_for(communicate.save(temp_path), timeout=35)
            duration = audio_duration(temp_path)
            os.replace(temp_path, output_path)
            return AudioResult(output_path, voice, duration)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning('Speech synthesis failed for %s using %s: %s', language, voice, type(exc).__name__)
        finally:
            # A complete older file remains usable until its replacement succeeds.
            if os.path.exists(temp_path):
                os.remove(temp_path)
    raise SpeechError(f'Chưa thể tạo giọng đọc {language}. Vui lòng thử lại sau.')
