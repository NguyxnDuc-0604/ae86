"""Interactive T-SQL console for the same SQL Server database as the application."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'services' / 'ai-pipeline-service'))
from sqlalchemy import text, inspect
from app.db.database import engine, SQLSERVER_SERVER, SQLSERVER_DATABASE

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
print(f'SQL Server: {SQLSERVER_SERVER} / {SQLSERVER_DATABASE}')
print('Ví dụ: SELECT TOP (10) * FROM dbo.exhibit;')
print('Gõ tables để xem bảng; exit để thoát. Có thể mở cùng database trong SSMS.')
while True:
    try:
        query = input('\nT-SQL> ').strip()
        if query.lower() in ['exit', 'quit', 'q']:
            break
        if not query:
            continue
        with engine.begin() as connection:
            if query.lower() == 'tables':
                print(', '.join(inspect(connection).get_table_names()))
                continue
            result = connection.execute(text(query))
            if result.returns_rows:
                print(' | '.join(result.keys()))
                for row in result.fetchmany(500):
                    print(' | '.join(str(value) for value in row))
            else:
                print(f'Đã thực thi, số dòng ảnh hưởng: {result.rowcount}')
    except (EOFError, KeyboardInterrupt):
        break
    except Exception as exc:
        print(f'Lỗi truy vấn: {exc}')
