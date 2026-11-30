"""Inspect the live SQL Server database used by FastAPI."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'services' / 'ai-pipeline-service'))
from sqlalchemy import inspect, text
from app.db.database import engine, SQLSERVER_SERVER, SQLSERVER_DATABASE

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

print(f'Microsoft SQL Server: {SQLSERVER_SERVER} / {SQLSERVER_DATABASE}')
print('SSMS: Windows Authentication, server .\\SQLEXPRESS, database WarRemnantsVoice')
with engine.connect() as connection:
    tables = inspect(connection).get_table_names()
    for name in sorted(tables):
        quoted = engine.dialect.identifier_preparer.quote(name)
        count = connection.scalar(text(f'SELECT COUNT_BIG(*) FROM {quoted}'))
        columns = ', '.join(column['name'] for column in inspect(connection).get_columns(name))
        print(f'\n{name}: {count} rows\n  {columns}')
