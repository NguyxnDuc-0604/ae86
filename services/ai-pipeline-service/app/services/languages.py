"""Canonical language codes shared by translation, audio generation and caching."""

VOICE_MAPPING = {
    'vi': 'vi-VN-HoaiMyNeural', 'en': 'en-US-AndrewNeural',
    'fr': 'fr-FR-HenriNeural', 'ja': 'ja-JP-KeitaNeural',
    'ko': 'ko-KR-SunHiNeural', 'zh': 'zh-CN-YunxiNeural',
    'de': 'de-DE-ConradNeural', 'es': 'es-ES-AlvaroNeural',
    'it': 'it-IT-DiegoNeural', 'ru': 'ru-RU-SvetlanaNeural',
    'th': 'th-TH-NiwatNeural', 'ar': 'ar-SA-HamedNeural',
    'pt': 'pt-BR-AntonioNeural', 'id': 'id-ID-ArdiNeural',
    'km': 'km-KH-PisethNeural', 'lo': 'lo-LA-KeomanyNeural',
}

# Every fallback stays in the selected language; never silently use English.
VOICE_ALTERNATIVES = {
    'vi': 'vi-VN-NamMinhNeural', 'en': 'en-US-JennyNeural',
    'fr': 'fr-FR-DeniseNeural', 'ja': 'ja-JP-NanamiNeural',
    'ko': 'ko-KR-InJoonNeural', 'zh': 'zh-CN-XiaoxiaoNeural',
    'de': 'de-DE-KatjaNeural', 'es': 'es-ES-ElviraNeural',
    'it': 'it-IT-ElsaNeural', 'ru': 'ru-RU-DmitryNeural',
    'th': 'th-TH-PremwadeeNeural', 'ar': 'ar-SA-ZariyahNeural',
    'pt': 'pt-BR-FranciscaNeural', 'id': 'id-ID-GadisNeural',
    'km': 'km-KH-SreymomNeural',
    'lo': 'lo-LA-ChanthavongNeural',
}


def valid_voice(language: str, voice: str) -> bool:
    language = normalize_language(language)
    return voice in (VOICE_MAPPING[language], VOICE_ALTERNATIVES.get(language), f'gtts:{language}') or (
        language == 'lo' and voice == 'mms:lo')


def normalize_language(code: str) -> str:
    code = code.strip().lower()
    if code in ('zh-cn', 'zh-hans'):
        code = 'zh'
    if code not in VOICE_MAPPING:
        raise ValueError(f'Ngôn ngữ không được hỗ trợ: {code}')
    return code
