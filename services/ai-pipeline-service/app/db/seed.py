from app.db.seed_content import INITIAL_EXHIBITS, MULTILINGUAL_SEEDS
import uuid
from app.services.languages import VOICE_MAPPING
from sqlalchemy.orm import Session
from app.db.models import (
    Exhibit,
    ContentSource,
    TourRoute,
    Glossary,
    SupportedLanguage,
    Localization,
    AudioMedia
)

def seed_database(db: Session):
    """
    Tự động khởi tạo dữ liệu mẫu chuẩn theo PRD (Bảo tàng Chứng tích Chiến tranh)
    nếu cơ sở dữ liệu chưa có dữ liệu.
    """
    # 1. Khởi tạo 15 Ngôn ngữ khả dụng (Supported Languages)
    if db.query(SupportedLanguage).count() == 0:
        print("[DB] Dang khoi tao danh muc 15 ngon ngu kha dung (Supported Languages)...")
        languages_data = [
            {"code": "vi", "name_vi": "Tiếng Việt", "native_name": "Tiếng Việt", "flag_icon": "🇻🇳", "voice_code": "vi-VN-HoaiMyNeural", "is_default": True, "sort_order": 1},
            {"code": "en", "name_vi": "Tiếng Anh", "native_name": "English", "flag_icon": "🇬🇧", "voice_code": "en-US-JennyNeural", "is_default": True, "sort_order": 2},
            {"code": "fr", "name_vi": "Tiếng Pháp", "native_name": "Français", "flag_icon": "🇫🇷", "voice_code": "fr-FR-DeniseNeural", "is_default": False, "sort_order": 3},
            {"code": "zh", "name_vi": "Tiếng Trung", "native_name": "中文", "flag_icon": "🇨🇳", "voice_code": "zh-CN-XiaoxiaoNeural", "is_default": False, "sort_order": 4},
            {"code": "ja", "name_vi": "Tiếng Nhật", "native_name": "日本語", "flag_icon": "🇯🇵", "voice_code": "ja-JP-NanamiNeural", "is_default": False, "sort_order": 5},
            {"code": "ko", "name_vi": "Tiếng Hàn", "native_name": "한국어", "flag_icon": "🇰🇷", "voice_code": "ko-KR-SunHiNeural", "is_default": False, "sort_order": 6},
            {"code": "es", "name_vi": "Tiếng Tây Ban Nha", "native_name": "Español", "flag_icon": "🇪🇸", "voice_code": "es-ES-ElviraNeural", "is_default": False, "sort_order": 7},
            {"code": "de", "name_vi": "Tiếng Đức", "native_name": "Deutsch", "flag_icon": "🇩🇪", "voice_code": "de-DE-KatjaNeural", "is_default": False, "sort_order": 8},
            {"code": "ru", "name_vi": "Tiếng Nga", "native_name": "Русский", "flag_icon": "🇷🇺", "voice_code": "ru-RU-SvetlanaNeural", "is_default": False, "sort_order": 9},
            {"code": "it", "name_vi": "Tiếng Ý", "native_name": "Italiano", "flag_icon": "🇮🇹", "voice_code": "it-IT-ElsaNeural", "is_default": False, "sort_order": 10},
            {"code": "th", "name_vi": "Tiếng Thái", "native_name": "ภาษาไทย", "flag_icon": "🇹🇭", "voice_code": "th-TH-PremwadeeNeural", "is_default": False, "sort_order": 11},
            {"code": "id", "name_vi": "Tiếng Indonesia", "native_name": "Bahasa Indonesia", "flag_icon": "🇮🇩", "voice_code": "id-ID-GadisNeural", "is_default": False, "sort_order": 12},
            {"code": "km", "name_vi": "Tiếng Khmer", "native_name": "ភាសាខ្មែរ", "flag_icon": "🇰🇭", "voice_code": "km-KH-PisethNeural", "is_default": False, "sort_order": 13},
            {"code": "lo", "name_vi": "Tiếng Lào", "native_name": "ພາສາລາວ", "flag_icon": "🇱🇦", "voice_code": "lo-LA-KeomanyNeural", "is_default": False, "sort_order": 14},
            {"code": "ar", "name_vi": "Tiếng Ả Rập", "native_name": "العربية", "flag_icon": "🇸🇦", "voice_code": "ar-SA-ZariyahNeural", "is_default": False, "sort_order": 15},
        ]
        for l in languages_data:
            db.add(SupportedLanguage(**l))
        db.commit()

    # Keep the language catalog consistent with the translation/TTS services.
    if not db.get(SupportedLanguage, 'pt'):
        db.add(SupportedLanguage(code='pt', name_vi='Tiếng Bồ Đào Nha',
            native_name='Português', flag_icon='🇧🇷', sort_order=16))
    for language in db.query(SupportedLanguage).all():
        if language.code in VOICE_MAPPING:
            language.voice_code = VOICE_MAPPING[language.code]
    db.commit()

    # 2. Khởi tạo Glossary nếu chưa có
    if db.query(Glossary).count() == 0:
        glossary_items = [
            Glossary(term_vi="Ấp Bắc", term_en="Ap Bac", context_note="Địa danh chiến dịch năm 1963"),
            Glossary(term_vi="Chiến dịch Hồ Chí Minh", term_en="Ho Chi Minh Campaign", context_note="Chiến dịch mùa Xuân 1975 giải phóng miền Nam"),
            Glossary(term_vi="Chứng tích chiến tranh", term_en="War Remnants", context_note="Tên chính thức của bảo tàng"),
            Glossary(term_vi="Mậu Thân 1968", term_en="Tet Offensive 1968", context_note="Cuộc Tổng tiến công và nổi dậy Xuân Mậu Thân"),
            Glossary(term_vi="Bảo tàng Chứng tích Chiến tranh", term_en="War Remnants Museum", context_note="Tên tổ chức"),
            Glossary(term_vi="Chuồng cọp", term_en="Tiger Cages", context_note="Hệ thống giam giữ đặc biệt tại nhà tù Côn Đảo"),
            Glossary(term_vi="Vua chiến trường", term_en="King of Battlefield", context_note="Biệt danh pháo tự hành M107 175mm"),
        ]
        db.add_all(glossary_items)
        db.commit()

    # 3. Khởi tạo Tuyến tham quan TourRoute nếu chưa có
    if db.query(TourRoute).count() == 0:
        tour_routes = [
            TourRoute(
                id="a0000000-0000-0000-0000-000000000001",
                title="Tuyến 1: Hiện vật ngoài trời & Phương tiện chiến tranh",
                description="Khám phá các loại máy bay, trực thăng và xe tăng chủ lực trong Chiến tranh Việt Nam được trưng bày tại sân ngoài trời.",
                ordered_exhibits_json=["UH1-BELL", "T54-390", "M107-175"],
                estimated_time=30,
                is_active=True
            ),
            TourRoute(
                id="a0000000-0000-0000-0000-000000000002",
                title="Tuyến 2: Chứng tích tội ác & Ký ức lịch sử",
                description="Tìm hiểu các chứng tích nhà tù, hậu quả chiến tranh và thắng lợi của Chiến dịch Hồ Chí Minh lịch sử.",
                ordered_exhibits_json=["CONDAO-CAGE", "HOCHIMINH-CAMPAIGN"],
                estimated_time=45,
                is_active=True
            )
        ]
        db.add_all(tour_routes)
        db.commit()

    # 4. Khởi tạo 5 hiện vật tiêu biểu
    if db.query(Exhibit).count() == 0:
        initial_exhibits = INITIAL_EXHIBITS

        for item in initial_exhibits:
            ex = Exhibit(
                id=item["id"],
                code=item["code"],
                title=item["title"],
                title_en=item["title_en"],
                room_id=item["room_id"],
                zone=item["zone"],
                period=item["period"],
                latitude=item["latitude"],
                longitude=item["longitude"],
                radius=item["radius"],
                thumbnail_url=item["thumbnail_url"],
                content_version=1,
                is_published=True,
                is_active=True
            )
            cs = ContentSource(
                exhibit_id=item["id"],
                original_text=item["original_text"],
                content_version=1
            )
            db.add(ex)
            db.add(cs)
        db.commit()

    # 5. Khởi tạo Bản dịch Đa ngôn ngữ (Localization) và Tệp âm thanh (AudioMedia)
    if db.query(Localization).count() == 0:
        from app.services.content_service import bundled_translation
        import re
        languages = db.query(SupportedLanguage).filter_by(is_active=True).all()
        for exhibit in db.query(Exhibit).all():
            source = db.query(ContentSource).filter_by(exhibit_id=exhibit.id).order_by(ContentSource.content_version.desc()).first()
            if source is None:
                continue
            for language in languages:
                prepared = bundled_translation(source.original_text or '', language.code, exhibit.code)
                if prepared is None:
                    continue
                narration = prepared['text']
                duration = prepared.get('duration', max(len(narration) * 0.07, 3.5))
                sentences = [part.strip() for part in re.split(r'(?<=[.!?])\s+', narration) if part.strip()]
                total = sum(map(len, sentences)) or 1
                position = 0.0
                timestamps = []
                for index, sentence in enumerate(sentences):
                    end = position + duration * len(sentence) / total
                    timestamps.append({'id': index, 'start': round(position, 2), 'end': round(end, 2), 'text': sentence})
                    position = end
                loc = Localization(exhibit_id=exhibit.id, language_code=language.code,
                    translated_title=prepared['title'], translated_text=narration,
                    timestamps_json=timestamps, content_version=exhibit.content_version,
                    is_reviewed=prepared.get('is_reviewed', False))
                db.add(loc)
                db.flush()
                db.add(AudioMedia(localization_id=loc.id,
                    file_url=f'/output/{exhibit.code}/{exhibit.code}_{language.code}.mp3',
                    storage_path=f'./output/{exhibit.code}/{exhibit.code}_{language.code}.mp3',
                    duration_seconds=duration, voice_code=VOICE_MAPPING[language.code],
                    content_version=exhibit.content_version, status='pending'))
        db.commit()
    print(f'[DB] SQL Server schema ready: 8 tables, {db.query(SupportedLanguage).count()} languages')
