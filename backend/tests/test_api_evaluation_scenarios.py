"""Task 18.2 — API evaluation.

Master file (Task 18.2): "Test validation, errors, investigation
lifecycle, approval/rejection, unknown IDs and wrong resource
relationships." Each of these six named categories gets at least one
dedicated test below for direct traceability to the master file's
wording - deeper per-endpoint coverage already exists in
test_asset_api.py, test_contract_api.py, test_vendor_api.py,
test_renewal_api.py, and test_recommendation_api.py.
"""

import uuid

import chromadb
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_approval_store, get_job_store, get_rag_tool, get_session_factory
from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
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
    collection = client.get_or_create_collection(name=f"api_eval_{uuid.uuid4().hex}")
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


# --- 1. Validation ---------------------------------------------------------


def test_validation_investigate_request_rejects_malformed_body(client: TestClient, db_session: Session):
    response = client.post("/renewals/investigate", json={"asset_id": "not-a-uuid", "years": -1})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert any("asset_id" in str(e.get("loc", "")) for e in detail)


def test_validation_pagination_query_params_rejected_out_of_range(client: TestClient, db_session: Session):
    assert client.get("/assets", params={"limit": -5}).status_code == 422
    assert client.get("/contracts", params={"offset": -1}).status_code == 422


# --- 2. Errors ---------------------------------------------------------------


def test_errors_investigate_nonexistent_asset_returns_clean_404_not_500(
    client: TestClient, db_session: Session
):
    response = client.post("/renewals/investigate", json={"asset_id": str(uuid.uuid4())})
    assert response.status_code == 404
    assert "detail" in response.json()


def test_errors_approve_recommendation_without_completed_investigation_returns_409(
    client: TestClient, db_session: Session
):
    job_store = app.dependency_overrides[get_job_store]()
    job = job_store.create(uuid.uuid4())  # left pending

    response = client.post(f"/recommendations/{job.job_id}/approve", json={"actor": "test-user"})
    assert response.status_code == 409


# --- 3. Investigation lifecycle -----------------------------------------------


def test_investigation_lifecycle_create_then_poll_reflects_final_state(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    accepted = client.post("/renewals/investigate", json={"asset_id": str(asset.id)})
    assert accepted.status_code == 202
    assert accepted.json()["status"] == "pending"

    job_id = accepted.json()["job_id"]
    status_response = client.get(f"/investigations/{job_id}")
    assert status_response.status_code == 200
    assert status_response.json()["status"] in ("completed", "failed")
    assert status_response.json()["completed_at"] is not None


# --- 4. Approval / rejection --------------------------------------------------


def test_approval_rejection_are_mutually_exclusive_terminal_states(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()
    job_id = client.post("/renewals/investigate", json={"asset_id": str(asset.id)}).json()["job_id"]

    reject_response = client.post(f"/recommendations/{job_id}/reject", json={"actor": "test-user", "comment": "not needed"})
    assert reject_response.status_code == 200
    assert reject_response.json()["action"] == "rejected"

    # Once rejected, approval is no longer possible - a terminal state.
    approve_after_reject = client.post(f"/recommendations/{job_id}/approve", json={"actor": "test-user"})
    assert approve_after_reject.status_code == 409


# --- 5. Unknown IDs ------------------------------------------------------------


def test_unknown_ids_return_404_across_all_id_based_endpoints(client: TestClient, db_session: Session):
    unknown = uuid.uuid4()
    assert client.get(f"/assets/{unknown}").status_code == 404
    assert client.get(f"/investigations/{unknown}").status_code == 404
    assert client.post(f"/recommendations/{unknown}/approve", json={"actor": "test-user"}).status_code == 404
    assert client.post(f"/recommendations/{unknown}/reject", json={"actor": "test-user"}).status_code == 404
    assert client.post("/renewals/investigate", json={"asset_id": str(unknown)}).status_code == 404


# --- 6. Wrong resource relationships -------------------------------------------


def test_wrong_resource_relationship_an_assets_id_is_not_a_job_or_recommendation_id(
    client: TestClient, db_session: Session
):
    # A well-formed UUID that genuinely identifies a real resource
    # (an Asset) - but of the wrong kind for these endpoints. Confirms
    # no cross-resource confusion: an Asset is never mistaken for an
    # investigation job or a recommendation.
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    assert client.get(f"/investigations/{asset.id}").status_code == 404
    assert client.post(f"/recommendations/{asset.id}/approve", json={"actor": "test-user"}).status_code == 404


def test_wrong_resource_relationship_a_contract_belongs_to_a_different_asset(
    client: TestClient, db_session: Session
):
    asset_a = make_asset(name="Asset A")
    asset_b = make_asset(name="Asset B")
    contract_for_b = Contract(
        name="B's Contract",
        contract_type=ContractType.SUPPORT,
        asset=asset_b,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )
    db_session.add_all([asset_a, contract_for_b])
    db_session.commit()

    contracts = client.get("/contracts").json()
    assert len(contracts) == 1
    assert contracts[0]["asset_id"] == str(asset_b.id)
    assert contracts[0]["asset_id"] != str(asset_a.id)
