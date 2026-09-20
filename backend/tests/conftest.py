"""Shared pytest fixtures for backend tests.

`db_session` provides a full-schema (Asset + Contract + Renewal),
foreign-key-enforced SQLite session so relationship, FK-integrity,
and delete-behavior tests (Task 2.3+) work without a live PostgreSQL
server. SQLite does not enforce foreign keys unless explicitly told
to, so this enables that per-connection to match real database
behavior.

`_a2a_servers` (Phase 28, autouse, session-scoped) starts the two
real, local A2A servers (`FinOps Agent`, `Cloud Optimization Agent`)
once for the whole test session, not once per test. Unlike Phase 27's
MCP server (a stdio subprocess, cheap enough to spawn fresh per call),
these are real, long-lived HTTP servers `RenewalRecommendationTool`
now calls on every `build_recommendation()` - and that method is
already called by 7+ pre-existing test files with no Phase-28
awareness at all (test_agent_evaluation_suite.py,
test_crew_evaluation.py, test_evidence_safety_messages.py,
test_flow_observability.py,
test_recommendation_evaluation_scenarios.py,
test_renewal_recommendation_agent.py,
test_renewal_recommendation_tool.py). Without this fixture, every one
of those tests would still pass (the real A2A call fails closed to
`evidence_available: False`, never a crash - the same honest-failure
principle every Tool in this project follows), but each would pay a
real ~0.6s connection-retry-then-fail-closed cost for no reason. This
fixture makes the common case fast and the advisory genuinely,
deterministically available, while every one of those tests remains
exactly as correct if the fixture were ever removed.
"""

import subprocess

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.a2a.lifecycle import ensure_a2a_servers_running
from app.db.base import Base
from app.db.models import Asset, Contract, Renewal  # noqa: F401 - registers tables on Base.metadata


@pytest.fixture(scope="session", autouse=True)
def _a2a_servers():
    """Starts the two real A2A servers via the same, shared
    `ensure_a2a_servers_running()` the real application
    (`app/main.py`) uses - so the test suite and the deployed
    application genuinely share one implementation, never two that
    could diverge. Only tears down the process(es) this call itself
    started (idempotent: if they were already running, e.g. because
    `app.main` was already imported during test collection, nothing
    here double-starts or double-tears-down them)."""
    processes = ensure_a2a_servers_running()

    yield

    for process in processes:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)

# Phase 23, Task 23.4: the write/action endpoints (POST
# /renewals/investigate, POST /recommendations/{id}/approve|reject)
# now require a real X-User-Role header (app/security/authorization.py).
# "approver" is the highest-privilege real role (a superset of
# "engineer"'s rights), used here as the default, generically-
# authorized test identity so every pre-existing test that exercises
# these endpoints' functional behavior (not their authorization
# boundary specifically) continues to reach that behavior. Task 23.4's
# own dedicated test file constructs its own, deliberately
# lower-privileged/missing-role clients to test the boundary itself.
AUTHORIZED_ROLE_HEADERS = {"X-User-Role": "approver"}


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
