"""Shared FastAPI dependencies for Phase 18's endpoints.

Separate from `app.db.session.get_db` (a per-request Session) because
`POST /renewals/investigate` runs work in a background task, after the
request's own session may already be closed - the background task
opens its own session via `session_factory()`, independent of the
request lifecycle. Each dependency is overridable in tests
(`app.dependency_overrides`), the same pattern already used for
`get_db` (Phase 4).
"""

from collections.abc import Callable

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.investigation_store import ApprovalStore, InvestigationJobStore, default_approval_store, default_job_store
from app.tools.rag_tool import RAGTool


def get_session_factory() -> Callable[[], Session]:
    return SessionLocal


def get_rag_tool() -> RAGTool:
    return RAGTool()


def get_job_store() -> InvestigationJobStore:
    return default_job_store


def get_approval_store() -> ApprovalStore:
    return default_approval_store
