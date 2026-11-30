"""Use prepared demo translations only when the Vietnamese source still matches."""
from app.db.seed_content import INITIAL_EXHIBITS, MULTILINGUAL_SEEDS
from app.db.sample_translations import SUPPLEMENTAL_TRANSLATIONS
from app.services.languages import normalize_language


def bundled_translation(source: str, language: str, code: str = None):
    language = normalize_language(language)
    sample = next((item for item in INITIAL_EXHIBITS
        if (code is None or item['code'] == code)
        and item['original_text'].strip() == source.strip()), None)
    if sample is None:
        return None
    if language == 'vi':
        return {'title': sample['title'], 'text': sample['original_text'], 'is_reviewed': False}
    for item in MULTILINGUAL_SEEDS:
        if item['exhibit_code'] == sample['code']:
            for translation in item['translations']:
                if translation['lang'] == language:
                    return {**translation, 'is_reviewed': True}
    draft = SUPPLEMENTAL_TRANSLATIONS.get(sample['code'], {}).get(language)
    if draft:
        return {'title': draft[0], 'text': draft[1], 'is_reviewed': False}
    return None
