"""Legacy import path; all runtime connections now use app.db.database / SQL Server."""
from app.db.database import Base, engine, SessionLocal, get_db, DATABASE_URL
