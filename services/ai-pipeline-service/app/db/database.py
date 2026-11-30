"""SQL Server connection shared by the application and management scripts."""
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base, sessionmaker

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def project_root(service_root):
    """The checkout is services/<service>; the Docker image runs directly in /app."""
    return service_root.parent.parent if service_root.parent.name == 'services' else service_root


PROJECT_ROOT = project_root(SERVICE_ROOT)
load_dotenv(PROJECT_ROOT / '.env')
load_dotenv(SERVICE_ROOT / '.env')
SQLSERVER_DATABASE = os.getenv('SQLSERVER_DATABASE', 'WarRemnantsVoice')
SQLSERVER_SERVER = os.getenv('SQLSERVER_SERVER', r'.\SQLEXPRESS')


def connection_url(database=None):
    override = os.getenv('DATABASE_URL')
    if override and database is None:
        parsed = make_url(override)
        if parsed.drivername != 'mssql+pyodbc' and not (
                os.getenv('APP_ENV') == 'test' and parsed.drivername == 'sqlite'):
            raise ValueError('Dự án dùng SQL Server. Hãy cấu hình SQLSERVER_SERVER và SQLSERVER_DATABASE.')
        return parsed
    driver = os.getenv('SQLSERVER_DRIVER', 'ODBC Driver 18 for SQL Server')
    options = {'driver': driver,
        'Encrypt': os.getenv('SQLSERVER_ENCRYPT', 'yes'),
        'TrustServerCertificate': os.getenv('SQLSERVER_TRUST_CERTIFICATE', 'yes'),
        'LongAsMax': 'Yes'}
    user = os.getenv('SQLSERVER_USERNAME') or None
    if user is None:
        options['Trusted_Connection'] = 'yes'
    return URL.create('mssql+pyodbc', username=user,
        password=os.getenv('SQLSERVER_PASSWORD') if user else None,
        host=SQLSERVER_SERVER, database=database or SQLSERVER_DATABASE, query=options)


DATABASE_URL = connection_url()
if DATABASE_URL.drivername == 'sqlite':  # Isolated unit tests only, never an application fallback.
    engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5,
        max_overflow=10, connect_args={'timeout': 10})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    with SessionLocal() as db:
        yield db
