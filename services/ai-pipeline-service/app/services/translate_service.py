import re
import unicodedata
import requests
from deep_translator import GoogleTranslator as _GoogleTranslator
from bs4 import BeautifulSoup
from app.utils.glossary import apply_glossary
from app.services.languages import normalize_language


class TranslationError(RuntimeError):
    pass


class GoogleTranslator(_GoogleTranslator):
    """The upstream helper has no HTTP timeout; bound every network request."""
    def translate(self, text, **kwargs):
        params = {**self._url_params, 'sl': self._source, 'tl': self._target, self.payload_key: text}
        response = requests.get(self._base_url, params=params, proxies=self.proxies, timeout=(10, 20))
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        element = soup.find(self._element_tag, self._element_query)
        if element is None:
            element = soup.find(self._element_tag, self._alt_element_query)
        if element is None:
            raise TranslationError('Dịch vụ dịch chưa trả về bản dịch hợp lệ.')
        return element.get_text(strip=True)


def _fold(text: str) -> str:
    text = unicodedata.normalize('NFD', text.lower()).replace('đ', 'd')
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())


def validate_translation(source: str, translated: str, target_lang: str) -> str:
    """Reject unchanged Vietnamese, including text with accents stripped."""
    if not isinstance(translated, str) or not translated.strip():
        raise TranslationError('Dịch vụ dịch trả về nội dung trống.')
    if normalize_language(target_lang) != 'vi' and _fold(source) == _fold(translated):
        # Short names, numbers and acronyms may legitimately remain unchanged.
        if len(re.findall(r'\w+', source)) >= 5:
            raise TranslationError('Bản dịch vẫn là tiếng Việt. Vui lòng thử lại khi có Internet.')
    return translated.strip()


def _chunks(text: str, limit: int = 3500):
    while len(text) > limit:
        split = text.rfind(' ', 0, limit + 1)
        if split <= 0:
            split = limit
        yield text[:split]
        text = text[split:].lstrip()
    if text:
        yield text


def translate_via_google_api(text: str, target_lang: str) -> str:
    target = normalize_language(target_lang)
    response = requests.get(
        'https://translate.googleapis.com/translate_a/single',
        params={'client': 'gtx', 'sl': 'vi', 'tl': 'zh-CN' if target == 'zh' else target,
                'dt': 't', 'q': text},
        headers={'User-Agent': 'Mozilla/5.0'}, timeout=(10, 30),
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, list) or not data or not isinstance(data[0], list):
        raise TranslationError('Dữ liệu trả về từ dịch vụ dịch không hợp lệ.')
    translated = ''.join(part[0] for part in data[0]
                         if isinstance(part, list) and part and isinstance(part[0], str))
    return validate_translation(text, translated, target)


def translate_text(text: str, target_lang: str) -> str:
    target = normalize_language(target_lang)
    if not text or not text.strip():
        return ''
    text = text.strip()
    if target == 'vi':
        return text
    try:
        def translate_chunk(chunk):
            try:
                result = GoogleTranslator(source='vi', target='zh-CN' if target == 'zh' else target).translate(chunk)
                return validate_translation(chunk, result, target)
            except Exception:
                return translate_via_google_api(chunk, target)

        translated = ' '.join(translate_chunk(chunk) for chunk in _chunks(text))
        validate_translation(text, translated, target)
        return apply_glossary(translated, target)
    except (requests.RequestException, ValueError, TypeError, TranslationError) as exc:
        # Never substitute the source text: that poisons the translation/audio cache.
        raise TranslationError(f'Không thể dịch sang {target}. Kiểm tra Internet và thử lại.') from exc
