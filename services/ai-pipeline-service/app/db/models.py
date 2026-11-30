"""Eight business tables based on the ER diagram embedded in WAR.docx.

Physical column names follow the diagram. Python synonyms preserve the existing
API. Cross-service exhibit identifiers remain logical references as specified.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import (Column, String, Unicode, UnicodeText, Integer, BigInteger,
    Numeric, Boolean, DateTime, JSON, Uuid, ForeignKey, UniqueConstraint,
    CheckConstraint, text)
from sqlalchemy.dialects.mssql import DATETIME2, NVARCHAR
from sqlalchemy.orm import relationship, synonym
from app.db.database import Base

LONG_TEXT = UnicodeText().with_variant(NVARCHAR(None), 'mssql')


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def identifier():
    return Column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()),
        server_default=text('newid()'))


def created_column(updated=False):
    return Column(DateTime().with_variant(DATETIME2(6), 'mssql'), nullable=False,
        default=utc_now, server_default=text('sysutcdatetime()'), onupdate=utc_now if updated else None)


class SupportedLanguage(Base):
    __tablename__ = 'supported_language'
    code = Column(String(10), primary_key=True)
    name_vi = Column(Unicode(100), nullable=False)
    native_name = Column(Unicode(100), nullable=False)
    flag_icon = Column(Unicode(10))
    voice_code = Column(String(50))
    is_default = Column(Boolean, nullable=False, default=False, server_default=text('0'))
    is_active = Column(Boolean, nullable=False, default=True, server_default=text('1'))
    sort_order = Column(Integer, nullable=False, default=0, server_default=text('0'))
    created_at = created_column()


class Exhibit(Base):
    __tablename__ = 'exhibit'
    __table_args__ = (CheckConstraint('content_version > 0', name='CK_exhibit_version'),
                     CheckConstraint('radius > 0', name='CK_exhibit_radius'))
    id = identifier()
    code = Column(String(50), unique=True, nullable=False)
    title = Column(Unicode(255), nullable=False)
    title_en = Column(Unicode(255))
    room_id = Column(String(50), nullable=False)
    zone = Column(Unicode(100), default='Khu trưng bày')
    period = Column(Unicode(100))
    latitude = Column(Numeric(10, 8))
    longitude = Column(Numeric(11, 8))
    radius = Column(Integer, nullable=False, default=15, server_default=text('15'))
    thumbnail_url = Column(Unicode(500))
    content_version = Column(Integer, nullable=False, default=1, server_default=text('1'))
    is_published = Column(Boolean, nullable=False, default=False, server_default=text('0'))
    is_active = Column(Boolean, nullable=False, default=True, server_default=text('1'))
    created_at = created_column()
    updated_at = created_column(updated=True)
    content_sources = relationship('ContentSource', back_populates='exhibit')


class ContentSource(Base):
    __tablename__ = 'content_source'
    __table_args__ = (UniqueConstraint('exhibit_id', 'content_version', name='UQ_content_source_version'),)
    id = identifier()
    exhibit_id = Column(Uuid(as_uuid=False), ForeignKey('exhibit.id', name='FK_content_source_exhibit'), nullable=False)
    original_text = Column(LONG_TEXT)
    original_audio_url = Column(Unicode(500))
    content_version = Column(Integer, nullable=False, default=1)
    created_at = created_column()
    exhibit = relationship('Exhibit', back_populates='content_sources')


class Localization(Base):
    __tablename__ = 'localization'
    __table_args__ = (
        UniqueConstraint('exhibit_id', 'language_code', 'content_version', name='UQ_localization_version'),
        CheckConstraint('content_version > 0', name='CK_localization_version'),
        CheckConstraint('timestamps_json IS NULL OR ISJSON(timestamps_json) = 1',
            name='CK_localization_json').ddl_if(dialect='mssql'),)
    id = identifier()
    exhibit_id = Column(Uuid(as_uuid=False), nullable=False, index=True)  # Logical cross-service reference.
    language_code = Column(String(10), ForeignKey('supported_language.code', name='FK_localization_language'), nullable=False)
    translated_title = Column(Unicode(255), nullable=False)
    translated_text = Column(LONG_TEXT, nullable=False)
    timestamps_json = Column(JSON(none_as_null=True))
    content_version = Column(Integer, nullable=False, default=1)
    is_reviewed = Column(Boolean, nullable=False, default=False, server_default=text('0'))
    created_at = created_column()
    updated_at = created_column(updated=True)
    audio_items = relationship('AudioMedia', back_populates='localization')


class AudioMedia(Base):
    __tablename__ = 'audio_media'
    __table_args__ = (CheckConstraint('duration >= 0 AND file_size >= 0', name='CK_audio_media_size'),)
    id = identifier()
    localization_id = Column(Uuid(as_uuid=False), ForeignKey('localization.id', name='FK_audio_media_localization'), nullable=False, index=True)
    file_path = Column(Unicode(500), nullable=False)
    duration = Column(Numeric(8, 2), nullable=False, default=0, server_default=text('0'))
    file_size = Column(BigInteger, nullable=False, default=0, server_default=text('0'))
    format = Column(String(10), nullable=False, default='mp3', server_default=text("'mp3'"))
    voice_model = Column(String(50))
    content_version = Column(Integer, nullable=False, default=1, server_default=text('1'))
    created_at = created_column()
    # Local/MinIO adapter metadata required by the existing streaming API.
    storage_path = Column(Unicode(500), nullable=False)
    bitrate_kbps = Column(Integer, default=128, server_default=text('128'))
    status = Column(String(20), nullable=False, default='ready', server_default=text("'ready'"))
    file_url = synonym('file_path')
    duration_seconds = synonym('duration')
    voice_code = synonym('voice_model')
    localization = relationship('Localization', back_populates='audio_items')


class TourRoute(Base):
    __tablename__ = 'tour_route'
    __table_args__ = (CheckConstraint('ISJSON(exhibits_order) = 1', name='CK_tour_route_json').ddl_if(dialect='mssql'),)
    id = identifier()
    name = Column(Unicode(255), nullable=False)
    description = Column(LONG_TEXT)
    estimated_duration = Column(Integer, nullable=False, default=45, server_default=text('45'))
    exhibits_order = Column(JSON, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default=text('1'))
    created_at = created_column()
    title = synonym('name')
    estimated_time = synonym('estimated_duration')
    ordered_exhibits_json = synonym('exhibits_order')


class Glossary(Base):
    __tablename__ = 'glossary'
    id = identifier()
    term_vi = Column(Unicode(150), unique=True, nullable=False)
    term_en = Column(Unicode(150), nullable=False)
    context_note = Column(LONG_TEXT)
    is_restricted = Column(Boolean, nullable=False, default=True, server_default=text('1'))
    created_at = created_column()


class ListeningMetric(Base):
    __tablename__ = 'listening_metric'
    __table_args__ = (CheckConstraint('listened_duration >= 0', name='CK_listening_metric_duration'),)
    id = identifier()
    exhibit_code = Column(String(50), nullable=False, index=True)
    language_code = Column(String(10), nullable=False)
    listened_duration = Column(Integer, nullable=False)
    trigger_type = Column(String(20), nullable=False)
    listened_at = created_column()
    # Retained logical identifier for compatibility with the document's data dictionary.
    exhibit_id = Column(Uuid(as_uuid=False))
    timestamp = synonym('listened_at')
