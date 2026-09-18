"""Shared pytest fixtures for backend tests.

`db_session` provides a full-schema (Asset + Contract + Renewal),
foreign-key-enforced SQLite session so relationship, FK-integrity,
and delete-behavior tests (Task 2.3+) work without a live PostgreSQL
server. SQLite does not enforce foreign keys unless explicitly told
to, so this enables that per-connection to match real database
behavior.
"""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Asset, Contract, Renewal  # noqa: F401 - registers tables on Base.metadata


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    session: Session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
