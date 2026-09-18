"""Database engine and session management.

SQLAlchemy's `create_engine` does not open a connection until a query
is actually executed, so importing this module (and therefore the
application) never requires a live PostgreSQL server.

The connection target is entirely environment-driven via
`DATABASE_URL` (see app.config.Settings) and defaults to a local,
non-production placeholder — never a real credential.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


def get_engine(database_url: str | None = None) -> Engine:
    """Build a SQLAlchemy engine for the given URL (or the configured default)."""
    url = database_url or get_settings().database_url
    return create_engine(url, pool_pre_ping=True)


engine = get_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI-compatible dependency that yields a request-scoped session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
