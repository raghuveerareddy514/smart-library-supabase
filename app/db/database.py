"""Database engine, session, and Base declarative model."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

# SQLite needs check_same_thread=False for FastAPI thread-pool access.
connect_args = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a per-request DB session.

    In Supabase (cloud) mode there is no SQLAlchemy session — yields None;
    the store layer talks to Supabase over PostgREST directly.
    """
    from app.db.supabase_client import is_supabase
    if is_supabase():
        yield None
        return
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
