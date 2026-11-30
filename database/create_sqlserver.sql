-- WarRemnantsVoice: SQL Server schema based on WAR.docx, Part III ER diagram.
-- Eight business tables. This script creates missing objects; it does not drop data.
-- Run in SSMS or: sqlcmd -S .\SQLEXPRESS -E -C -b -f 65001 -i database\create_sqlserver.sql
USE [master];
GO
IF DB_ID(N'WarRemnantsVoice') IS NULL EXEC(N'CREATE DATABASE [WarRemnantsVoice]');
GO
USE [WarRemnantsVoice];
GO
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
-- exhibit_id in localization/listening_metric is a logical cross-service reference.
-- Foreign keys shown physically in the ERD are enforced for content, language and audio.

IF OBJECT_ID(N'dbo.exhibit', N'U') IS NULL
BEGIN
CREATE TABLE exhibit (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	code VARCHAR(50) NOT NULL,
	title NVARCHAR(255) NOT NULL,
	title_en NVARCHAR(255) NULL,
	room_id VARCHAR(50) NOT NULL,
	zone NVARCHAR(100) NULL,
	period NVARCHAR(100) NULL,
	latitude NUMERIC(10, 8) NULL,
	longitude NUMERIC(11, 8) NULL,
	radius INTEGER NOT NULL DEFAULT 15,
	thumbnail_url NVARCHAR(500) NULL,
	content_version INTEGER NOT NULL DEFAULT 1,
	is_published BIT NOT NULL DEFAULT 0,
	is_active BIT NOT NULL DEFAULT 1,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	updated_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	PRIMARY KEY (id),
	CONSTRAINT [CK_exhibit_version] CHECK (content_version > 0),
	CONSTRAINT [CK_exhibit_radius] CHECK (radius > 0),
	UNIQUE (code)
);
END;
GO

IF OBJECT_ID(N'dbo.glossary', N'U') IS NULL
BEGIN
CREATE TABLE glossary (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	term_vi NVARCHAR(150) NOT NULL,
	term_en NVARCHAR(150) NOT NULL,
	context_note NVARCHAR(max) NULL,
	is_restricted BIT NOT NULL DEFAULT 1,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	PRIMARY KEY (id),
	UNIQUE (term_vi)
);
END;
GO

IF OBJECT_ID(N'dbo.listening_metric', N'U') IS NULL
BEGIN
CREATE TABLE listening_metric (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	exhibit_code VARCHAR(50) NOT NULL,
	language_code VARCHAR(10) NOT NULL,
	listened_duration INTEGER NOT NULL,
	trigger_type VARCHAR(20) NOT NULL,
	listened_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	exhibit_id UNIQUEIDENTIFIER NULL,
	PRIMARY KEY (id),
	CONSTRAINT [CK_listening_metric_duration] CHECK (listened_duration >= 0)
);
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'ix_listening_metric_exhibit_code' AND object_id = OBJECT_ID(N'dbo.listening_metric'))
CREATE INDEX ix_listening_metric_exhibit_code ON listening_metric (exhibit_code);
GO

IF OBJECT_ID(N'dbo.supported_language', N'U') IS NULL
BEGIN
CREATE TABLE supported_language (
	code VARCHAR(10) NOT NULL,
	name_vi NVARCHAR(100) NOT NULL,
	native_name NVARCHAR(100) NOT NULL,
	flag_icon NVARCHAR(10) NULL,
	voice_code VARCHAR(50) NULL,
	is_default BIT NOT NULL DEFAULT 0,
	is_active BIT NOT NULL DEFAULT 1,
	sort_order INTEGER NOT NULL DEFAULT 0,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	PRIMARY KEY (code)
);
END;
GO

IF OBJECT_ID(N'dbo.tour_route', N'U') IS NULL
BEGIN
CREATE TABLE tour_route (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	name NVARCHAR(255) NOT NULL,
	description NVARCHAR(max) NULL,
	estimated_duration INTEGER NOT NULL DEFAULT 45,
	exhibits_order NVARCHAR(max) NOT NULL,
	is_active BIT NOT NULL DEFAULT 1,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	PRIMARY KEY (id),
	CONSTRAINT [CK_tour_route_json] CHECK (ISJSON(exhibits_order) = 1)
);
END;
GO

IF OBJECT_ID(N'dbo.content_source', N'U') IS NULL
BEGIN
CREATE TABLE content_source (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	exhibit_id UNIQUEIDENTIFIER NOT NULL,
	original_text NVARCHAR(max) NULL,
	original_audio_url NVARCHAR(500) NULL,
	content_version INTEGER NOT NULL,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	PRIMARY KEY (id),
	CONSTRAINT [UQ_content_source_version] UNIQUE (exhibit_id, content_version),
	CONSTRAINT [FK_content_source_exhibit] FOREIGN KEY(exhibit_id) REFERENCES exhibit (id)
);
END;
GO

IF OBJECT_ID(N'dbo.localization', N'U') IS NULL
BEGIN
CREATE TABLE localization (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	exhibit_id UNIQUEIDENTIFIER NOT NULL,
	language_code VARCHAR(10) NOT NULL,
	translated_title NVARCHAR(255) NOT NULL,
	translated_text NVARCHAR(max) NOT NULL,
	timestamps_json NVARCHAR(max) NULL,
	content_version INTEGER NOT NULL,
	is_reviewed BIT NOT NULL DEFAULT 0,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	updated_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	PRIMARY KEY (id),
	CONSTRAINT [UQ_localization_version] UNIQUE (exhibit_id, language_code, content_version),
	CONSTRAINT [CK_localization_version] CHECK (content_version > 0),
	CONSTRAINT [CK_localization_json] CHECK (timestamps_json IS NULL OR ISJSON(timestamps_json) = 1),
	CONSTRAINT [FK_localization_language] FOREIGN KEY(language_code) REFERENCES supported_language (code)
);
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'ix_localization_exhibit_id' AND object_id = OBJECT_ID(N'dbo.localization'))
CREATE INDEX ix_localization_exhibit_id ON localization (exhibit_id);
GO

IF OBJECT_ID(N'dbo.audio_media', N'U') IS NULL
BEGIN
CREATE TABLE audio_media (
	id UNIQUEIDENTIFIER NOT NULL DEFAULT newid(),
	localization_id UNIQUEIDENTIFIER NOT NULL,
	file_path NVARCHAR(500) NOT NULL,
	duration NUMERIC(8, 2) NOT NULL DEFAULT 0,
	file_size BIGINT NOT NULL DEFAULT 0,
	format VARCHAR(10) NOT NULL DEFAULT 'mp3',
	voice_model VARCHAR(50) NULL,
	content_version INTEGER NOT NULL DEFAULT 1,
	created_at DATETIME2(6) NOT NULL DEFAULT sysutcdatetime(),
	storage_path NVARCHAR(500) NOT NULL,
	bitrate_kbps INTEGER NULL DEFAULT 128,
	status VARCHAR(20) NOT NULL DEFAULT 'ready',
	PRIMARY KEY (id),
	CONSTRAINT [CK_audio_media_size] CHECK (duration >= 0 AND file_size >= 0),
	CONSTRAINT [FK_audio_media_localization] FOREIGN KEY(localization_id) REFERENCES localization (id)
);
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'ix_audio_media_localization_id' AND object_id = OBJECT_ID(N'dbo.audio_media'))
CREATE INDEX ix_audio_media_localization_id ON audio_media (localization_id);
GO
