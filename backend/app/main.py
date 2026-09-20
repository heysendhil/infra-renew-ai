import os

from fastapi import FastAPI

from app.a2a.lifecycle import ensure_a2a_servers_running
from app.api.assets import router as assets_router
from app.api.contracts import router as contracts_router
from app.api.dashboard import router as dashboard_router
from app.api.recommendations import router as recommendations_router
from app.api.renewals import router as renewals_router
from app.api.vendors import router as vendors_router
from app.config import get_settings
from app.health import router as health_router
from app.observability.logging_config import configure_logging
from app.observability.middleware import ObservabilityMiddleware
from app.observability.tracing import configure_tracing
from app.security.security_headers import SecurityHeadersMiddleware

settings = get_settings()

configure_logging()
configure_tracing()

# Phase 28: starts the two real, local A2A demo servers (FinOps Agent,
# Cloud Optimization Agent) this application's own Cost Optimization
# Agent/RenewalRecommendationTool calls into - unlike Phase 27's MCP
# server (spawned fresh per call), these are long-lived HTTP servers
# that must be running before the first real request reaches them, or
# every request would genuinely, correctly fail closed
# (evidence_available: False) rather than ever showing a real
# advisory. Idempotent and safe under `pytest` too - every test file
# that imports this module either finds the ports already running
# (started by an earlier import, or by tests/conftest.py's own
# session-scoped fixture, which calls this exact same function) or
# starts them itself; never double-started, per
# `ensure_a2a_servers_running()`'s own port check.
ensure_a2a_servers_running()

# Phase 24, Task 24.3: no Alembic/migration tool is an authorized V1
# technology, and no seed/migration step exists elsewhere - a fresh
# Docker Compose Postgres container has no tables at all otherwise.
# Guarded behind an explicit, off-by-default env var (Docker Compose
# sets it for the backend service only) so this NEVER runs during
# `pytest` or local dev against an already-migrated database - every
# test imports this module, and an unguarded call here would attempt a
# real Postgres connection on every test collection.
if os.getenv("CREATE_TABLES_ON_STARTUP", "false").lower() == "true":
    import app.db.models  # noqa: F401 - import registers every ORM entity on Base.metadata
    from app.db.base import Base
    from app.db.session import engine

    Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(ObservabilityMiddleware)

app.include_router(health_router)
app.include_router(assets_router)
app.include_router(contracts_router)
app.include_router(vendors_router)
app.include_router(renewals_router)
app.include_router(recommendations_router)
app.include_router(dashboard_router)
