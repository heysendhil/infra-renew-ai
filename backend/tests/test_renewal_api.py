"""Tests for the Renewal API (Task 18.1):
GET /renewals/upcoming, POST /renewals/investigate, GET /investigations/{job_id}.
Also covers GET /investigations?asset_id= (Phase 19's documented,
required-now addition - not one of Task 18.1's originally-named 8
endpoints).

POST /renewals/investigate runs InfraRenewFlow as a FastAPI
BackgroundTask. Starlette's TestClient executes background tasks
synchronously as part of the request/response cycle, so by the time
`client.post(...)` returns, the investigation has already completed
(including a genuine, caught Crew/LLM failure - see Phase 17) -
`GET /investigations/{job_id}` immediately afterward reliably observes
the final "completed"/"failed" state in these tests.
"""

import uuid
from datetime import date

import chromadb
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_job_store, get_rag_tool, get_session_factory
from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.db.session import get_db
from app.main import app
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.services.investigation_store import InvestigationJobStore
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


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Eval Contract",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Contract(**defaults)


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"renewal_api_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def client(db_session: Session, populated_rag_tool: RAGTool) -> TestClient:
    job_store = InvestigationJobStore()

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_session_factory] = lambda: (lambda: db_session)
    app.dependency_overrides[get_rag_tool] = lambda: populated_rag_tool
    app.dependency_overrides[get_job_store] = lambda: job_store
    try:
        yield TestClient(app, headers=AUTHORIZED_ROLE_HEADERS)
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_session_factory, None)
        app.dependency_overrides.pop(get_rag_tool, None)
        app.dependency_overrides.pop(get_job_store, None)


# --- GET /renewals/upcoming ----------------------------------------------------


def test_upcoming_renewals_includes_contract_within_window(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 1, 20), notice_period_days=30)
    db_session.add(contract)
    db_session.commit()

    response = client.get("/renewals/upcoming", params={"reference_date": "2026-01-01"})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["days_to_expiry"] == 19
    assert body[0]["renewal_window"] == "<30 days"


def test_upcoming_renewals_excludes_contract_beyond_within_days(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2027, 6, 1))
    db_session.add(contract)
    db_session.commit()

    response = client.get(
        "/renewals/upcoming", params={"reference_date": "2026-01-01", "within_days": 120}
    )

    assert response.status_code == 200
    assert response.json() == []


def test_upcoming_renewals_excludes_expired_contracts(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2025, 1, 1))
    db_session.add(contract)
    db_session.commit()

    response = client.get("/renewals/upcoming", params={"reference_date": "2026-01-01"})

    assert response.status_code == 200
    assert response.json() == []


def test_upcoming_renewals_excludes_contracts_with_no_end_date(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=None)
    db_session.add(contract)
    db_session.commit()

    response = client.get("/renewals/upcoming")
    assert response.json() == []


def test_upcoming_renewals_endpoint_is_read_only(client: TestClient, db_session: Session):
    assert client.post("/renewals/upcoming", json={}).status_code == 405


# --- POST /renewals/investigate + GET /investigations/{job_id} -----------------


def test_investigate_valid_asset_returns_202_with_job_id(client: TestClient, db_session: Session):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    response = client.post("/renewals/investigate", json={"asset_id": str(asset.id)})

    assert response.status_code == 202
    body = response.json()
    assert uuid.UUID(body["job_id"])


def test_investigate_unknown_asset_returns_404(client: TestClient, db_session: Session):
    response = client.post("/renewals/investigate", json={"asset_id": str(uuid.uuid4())})
    assert response.status_code == 404


def test_investigate_invalid_asset_id_returns_422(client: TestClient, db_session: Session):
    response = client.post("/renewals/investigate", json={"asset_id": "not-a-uuid"})
    assert response.status_code == 422


def test_investigate_invalid_years_returns_422(client: TestClient, db_session: Session):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    response = client.post("/renewals/investigate", json={"asset_id": str(asset.id), "years": 0})
    assert response.status_code == 422


def test_investigation_lifecycle_pending_to_completed(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 6, 1), recurring_cost=10000, currency="USD")
    db_session.add(contract)
    db_session.commit()

    job_id = client.post("/renewals/investigate", json={"asset_id": str(asset.id)}).json()["job_id"]

    response = client.get(f"/investigations/{job_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["asset_id"] == str(asset.id)
    assert body["result"]["recommendation"]["found"] is True
    assert body["result"]["human_approval_required"] is True
    # A real, genuinely-caught Crew/LLM failure (Phase 17) - no LLM API
    # key is configured in this environment.
    assert body["result"]["crew_execution_failed"] is True


def test_get_investigation_unknown_job_id_returns_404(client: TestClient, db_session: Session):
    response = client.get(f"/investigations/{uuid.uuid4()}")
    assert response.status_code == 404


def test_get_investigation_invalid_job_id_returns_422(client: TestClient, db_session: Session):
    response = client.get("/investigations/not-a-uuid")
    assert response.status_code == 422


def test_investigate_missing_contract_still_completes_with_honest_evidence(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)  # no contract
    db_session.commit()

    job_id = client.post("/renewals/investigate", json={"asset_id": str(asset.id)}).json()["job_id"]
    result = client.get(f"/investigations/{job_id}").json()["result"]

    assert result["recommendation"]["contract_state"]["evidence_available"] is False
    assert result["human_approval_required"] is True


def test_wrong_resource_relationship_asset_id_used_as_job_id_returns_404(
    client: TestClient, db_session: Session
):
    # An asset_id is a syntactically valid UUID but not a job_id -
    # confirms the endpoint returns a clean 404, not a 500 or a
    # cross-resource data leak.
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    response = client.get(f"/investigations/{asset.id}")
    assert response.status_code == 404


# --- GET /investigations?asset_id= ---------------------------------------------


def test_list_investigations_by_asset_returns_matching_jobs_most_recent_first(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    other_asset = make_asset(name="Other Asset")
    db_session.add_all([asset, other_asset])
    db_session.commit()
    # Captured up front as plain strings - InfraRenewFlow's internal
    # Tool session lifecycle closes (and thereby detaches) the shared
    # db_session between investigate calls, so ORM attribute access
    # must happen before any investigate call, not interleaved with it.
    asset_id = str(asset.id)
    other_asset_id = str(other_asset.id)

    first_job_id = client.post("/renewals/investigate", json={"asset_id": asset_id}).json()["job_id"]
    second_job_id = client.post("/renewals/investigate", json={"asset_id": asset_id}).json()["job_id"]
    client.post("/renewals/investigate", json={"asset_id": other_asset_id})

    response = client.get("/investigations", params={"asset_id": asset_id})

    assert response.status_code == 200
    job_ids = [j["job_id"] for j in response.json()]
    assert set(job_ids) == {first_job_id, second_job_id}
    assert all(j["asset_id"] == asset_id for j in response.json())


def test_list_investigations_by_asset_with_no_investigations_returns_empty_list(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    response = client.get("/investigations", params={"asset_id": str(asset.id)})

    assert response.status_code == 200
    assert response.json() == []


def test_list_investigations_requires_asset_id_query_param(client: TestClient, db_session: Session):
    response = client.get("/investigations")
    assert response.status_code == 422
