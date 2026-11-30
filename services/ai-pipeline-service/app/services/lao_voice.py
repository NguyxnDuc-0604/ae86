"""Optional offline Lao speech using Meta's language-specific MMS model.

Model: facebook/mms-tts-lao, CC-BY-NC-4.0. Install with setup_lao_voice.py.
Nothing is downloaded or sent outside the machine during synthesis.
"""
from functools import lru_cache
import importlib.util
import os
from pathlib import Path
import re
import threading

MODEL_ID = 'facebook/mms-tts-lao'
MODEL_REVISION = 'ba8ab6c7861b037a44902547b9c74a106bf31136'
DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[2] / '.models' / 'mms-tts-lao'
_lock = threading.Lock()


def model_directory():
    return Path(os.environ.get('LAO_TTS_MODEL_DIR', str(DEFAULT_MODEL_DIR))).resolve()


def local_lao_available():
    directory = model_directory()
    return (any((directory / name).is_file() for name in ['model.safetensors', 'pytorch_model.bin'])
            and all(importlib.util.find_spec(name) is not None
                    for name in ['torch', 'transformers', 'uroman', 'lameenc']))


@lru_cache(maxsize=1)
def _load(directory):
    import torch
    from transformers import AutoTokenizer, VitsModel
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False)
    model = VitsModel.from_pretrained(directory, local_files_only=True).eval()
    return tokenizer, model


def save_lao_audio(text, output_path):
    import numpy as np
    import torch
    import lameenc

    if not local_lao_available():
        raise RuntimeError('Chưa cài giọng Lào cục bộ. Chạy setup_lao_voice.py trước.')
    with _lock:
        tokenizer, model = _load(str(model_directory()))
        torch.manual_seed(7)
        audio_parts = []
        sentences = [part.strip() for part in re.split(r'(?<=[.!?])\s+', text) if part.strip()]
        for sentence in sentences:
            inputs = tokenizer(sentence, return_tensors='pt')
            if inputs['input_ids'].numel() == 0:
                raise RuntimeError('Bộ đọc Lào không nhận được nội dung hợp lệ.')
            with torch.inference_mode():
                wave = model(**inputs).waveform[0].cpu().numpy()
            if not np.isfinite(wave).all() or np.max(np.abs(wave)) < 0.00001:
                raise RuntimeError('Bộ đọc Lào không tạo được tiếng nói.')
            audio_parts.append(wave)
            audio_parts.append(np.zeros(int(model.config.sampling_rate * 0.18), dtype=np.float32))
        if not audio_parts:
            raise RuntimeError('Không có nội dung tiếng Lào để đọc.')
        pcm = (np.clip(np.concatenate(audio_parts), -1, 1) * 32767).astype('<i2')
        encoder = lameenc.Encoder()
        encoder.set_bit_rate(64)
        encoder.set_in_sample_rate(model.config.sampling_rate)
        encoder.set_channels(1)
        encoder.set_quality(2)
        Path(output_path).write_bytes(encoder.encode(pcm.tobytes()) + encoder.flush())
