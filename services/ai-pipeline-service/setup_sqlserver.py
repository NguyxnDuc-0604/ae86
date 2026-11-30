"""Create the project SQL Server database and its eight tables, without dropping data."""
import argparse
import re
from sqlalchemy import create_engine, text
from app.db.database import Base, engine, connection_url, SQLSERVER_DATABASE, SessionLocal
from app.db import models
from app.db.seed import seed_database


def setup(import_from=None, seed=False):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', SQLSERVER_DATABASE):
        raise ValueError('Invalid SQLSERVER_DATABASE name')
    master = create_engine(connection_url('master'), isolation_level='AUTOCOMMIT', connect_args={'timeout': 10})
    try:
        with master.connect() as conn:
            if conn.scalar(text('SELECT DB_ID(:name)'), {'name': SQLSERVER_DATABASE}) is None:
                conn.exec_driver_sql(f'CREATE DATABASE [{SQLSERVER_DATABASE}]')
                print(f'Created SQL Server database: {SQLSERVER_DATABASE}')
    finally:
        master.dispose()
    Base.metadata.create_all(engine)
    if import_from:
        from migrate_legacy_database import import_sqlite
        import_sqlite(import_from)
    if seed:
        with SessionLocal() as db:
            seed_database(db)
    with engine.connect() as conn:
        print('SQL Server ready:', conn.scalar(text('SELECT DB_NAME()')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-sqlite', metavar='READ_ONLY_SOURCE_FILE')
    parser.add_argument('--seed', action='store_true')
    args = parser.parse_args()
    setup(args.import_sqlite, args.seed)
