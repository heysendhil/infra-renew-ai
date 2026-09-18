"""Tests for the database/ORM foundation.

These tests validate the foundation itself (engine creation, session
lifecycle, declarative Base mechanics) without requiring a live
PostgreSQL server. A throwaway in-memory SQLite engine is used only
to exercise the ORM machinery here in tests; it is not the
application's configured database and is never used outside this
test module.
"""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, sessionmaker

from app.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db, get_engine

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def test_default_database_url_is_postgresql_and_env_driven():
    settings = get_settings()

    assert settings.database_url.startswith("postgresql")

    overridden = Settings(database_url="postgresql+psycopg://user:pass@example-host:5432/db")
    assert overridden.database_url == "postgresql+psycopg://user:pass@example-host:5432/db"


def test_engine_creation_does_not_require_a_live_database():
    # create_engine() is lazy: building it must not attempt a connection.
    engine = get_engine("postgresql+psycopg://postgres:postgres@localhost:5432/infrarenew")

    assert str(engine.url).startswith("postgresql+psycopg://")


def test_declarative_base_and_session_round_trip():
    class ExampleRecord(Base):
        """Throwaway model defined only in this test to exercise Base."""

        __tablename__ = "test_db_foundation_example"

        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        name: Mapped[str] = mapped_column(String, nullable=False)

    test_engine = get_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=test_engine, tables=[ExampleRecord.__table__])
    TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    with TestSessionLocal() as session:
        session.add(ExampleRecord(id=1, name="round-trip"))
        session.commit()

        fetched = session.get(ExampleRecord, 1)
        assert fetched is not None
        assert fetched.name == "round-trip"

    Base.metadata.remove(ExampleRecord.__table__)


def test_get_db_yields_and_closes_a_session():
    generator = get_db()
    session = next(generator)

    try:
        assert session.is_active
    finally:
        generator.close()
