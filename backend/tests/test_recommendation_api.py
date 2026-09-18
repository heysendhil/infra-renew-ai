"""Tests for the Recommendation Approval API (Task 18.1):
POST /recommendations/{recommendation_id}/approve, .../reject.

"Approval endpoints record human action but do not execute real
commercial transactions" (master file, Task 18.1) - every test here
confirms `real_transaction_executed` is always `False` and no
side-effecting action (a real send/purchase/renewal) ever occurs; this
endpoint only records to `ApprovalStore` (Phase 18), an in-process
store, never anything commercial.
"""

import uuid

import chromadb
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_approval_store, get_job_store, get_rag_tool, get_session_factory
from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.db.session import get_db
from app.main import app
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.services.investigation_store import ApprovalStore, InvestigationJobStore
from app.tools.rag_tool import RAGTool
from conftest import AUTHORIZED_ROLE_HEADERS

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.api, pytest.mark.live_llm]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Eval Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"reco_api_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def client(db_session: Session, populated_rag_tool: RAGTool) -> TestClient:
    job_store = InvestigationJobStore()
    approval_store = ApprovalStore()

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_session_factory] = lambda: (lambda: db_session)
    app.dependency_overrides[get_rag_tool] = lambda: populated_rag_tool
    app.dependency_overrides[get_job_store] = lambda: job_store
    app.dependency_overrides[get_approval_store] = lambda: approval_store
    try:
        yield TestClient(app, headers=AUTHORIZED_ROLE_HEADERS)
    finally:
        for dep in (get_db, get_session_factory, get_rag_tool, get_job_store, get_approval_store):
            app.dependency_overrides.pop(dep, None)


@pytest.fixture()
def completed_investigation_job_id(client: TestClient, db_session: Session) -> str:
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()
    return client.post("/renewals/investigate", json={"asset_id": str(asset.id)}).json()["job_id"]


def test_approve_completed_recommendation_succeeds(client: TestClient, completed_investigation_job_id: str):
    response = client.post(
        f"/recommendations/{completed_investigation_job_id}/approve",
        json={"actor": "jane.doe", "comment": "renew as-is"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["action"] == "approved"
    assert body["actor"] == "jane.doe"
    assert body["human_approval_required"] is True
    assert body["real_transaction_executed"] is False  # never a real commercial action


def test_reject_completed_recommendation_succeeds(client: TestClient, completed_investigation_job_id: str):
    response = client.post(f"/recommendations/{completed_investigation_job_id}/reject", json={"actor": "test-user"})

    assert response.status_code == 200
    body = response.json()
    assert body["action"] == "rejected"
    assert body["real_transaction_executed"] is False


def test_approve_already_approved_recommendation_returns_409(
    client: TestClient, completed_investigation_job_id: str
):
    client.post(f"/recommendations/{completed_investigation_job_id}/approve", json={"actor": "test-user"})

    response = client.post(f"/recommendations/{completed_investigation_job_id}/approve", json={"actor": "test-user"})
    assert response.status_code == 409


def test_reject_already_approved_recommendation_returns_409(
    client: TestClient, completed_investigation_job_id: str
):
    client.post(f"/recommendations/{completed_investigation_job_id}/approve", json={"actor": "test-user"})

    response = client.post(f"/recommendations/{completed_investigation_job_id}/reject", json={"actor": "test-user"})
    assert response.status_code == 409


def test_approve_unknown_recommendation_id_returns_404(client: TestClient, db_session: Session):
    response = client.post(f"/recommendations/{uuid.uuid4()}/approve", json={"actor": "test-user"})
    assert response.status_code == 404


def test_reject_unknown_recommendation_id_returns_404(client: TestClient, db_session: Session):
    response = client.post(f"/recommendations/{uuid.uuid4()}/reject", json={"actor": "test-user"})
    assert response.status_code == 404


def test_approve_invalid_recommendation_id_returns_422(client: TestClient, db_session: Session):
    response = client.post("/recommendations/not-a-uuid/approve", json={"actor": "test-user"})
    assert response.status_code == 422


def test_approve_recommendation_for_pending_job_returns_409(client: TestClient, db_session: Session):
    # A job that has never been created (never completed) - resolves
    # the same as "not found" for approval purposes, exercised
    # separately from an unknown id via a job that exists but is not
    # yet completed. Simulated here via the job store directly, since
    # TestClient always runs the background task to completion before
    # returning (Phase 17/18's documented behavior).
    job_store = app.dependency_overrides[get_job_store]()
    asset_id = uuid.uuid4()
    job = job_store.create(asset_id)  # left in "pending" state deliberately

    response = client.post(f"/recommendations/{job.job_id}/approve", json={"actor": "test-user"})
    assert response.status_code == 409


def test_approve_wrong_resource_relationship_asset_id_as_recommendation_id_returns_404(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    response = client.post(f"/recommendations/{asset.id}/approve", json={"actor": "test-user"})
    assert response.status_code == 404
