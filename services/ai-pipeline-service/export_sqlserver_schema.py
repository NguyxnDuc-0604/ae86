"""Export an idempotent SSMS/sqlcmd script from the application's actual models."""
from pathlib import Path
from sqlalchemy.dialects import mssql
from sqlalchemy.schema import CreateTable, CreateIndex
from app.db.database import Base, PROJECT_ROOT, SQLSERVER_DATABASE
from app.db import models


def export_schema():
    dialect = mssql.dialect()
    name = SQLSERVER_DATABASE.replace(']', ']]')
    parts = [f'''-- WarRemnantsVoice: SQL Server schema based on WAR.docx, Part III ER diagram.
-- Eight business tables. This script creates missing objects; it does not drop data.
-- Run in SSMS or: sqlcmd -S .\\SQLEXPRESS -E -C -b -f 65001 -i database\\create_sqlserver.sql
USE [master];
GO
IF DB_ID(N'{name}') IS NULL EXEC(N'CREATE DATABASE [{name}]');
GO
USE [{name}];
GO
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
-- exhibit_id in localization/listening_metric is a logical cross-service reference.
-- Foreign keys shown physically in the ERD are enforced for content, language and audio.
''']
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=dialect)).strip()
        parts.append(f"IF OBJECT_ID(N'dbo.{table.name}', N'U') IS NULL\nBEGIN\n{ddl};\nEND;\nGO\n")
        for index in sorted(table.indexes, key=lambda item: item.name):
            ddl = str(CreateIndex(index).compile(dialect=dialect))
            parts.append(f"IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'{index.name}' "
                         f"AND object_id = OBJECT_ID(N'dbo.{table.name}'))\n{ddl};\nGO\n")
    output = PROJECT_ROOT / 'database' / 'create_sqlserver.sql'
    output.write_text('\n'.join(line.rstrip() for line in '\n'.join(parts).splitlines()) + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    export_schema()
