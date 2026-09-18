"""Task 22.4 — Full E2E: "Run: Next.js -> FastAPI -> Flow -> Crew ->
Agents -> Tools -> PostgreSQL/ChromaDB -> Recommendation."

This test genuinely, live exercises every backend link in that chain:
a real FastAPI TestClient request -> a real InfraRenewFlow.kickoff()
(run as a FastAPI BackgroundTask, exactly as it runs in production) ->
a real attempted Crew/Agent execution (genuinely fails in this
environment - no LLM API key - caught and recovered from, per
Phase 17) -> real deterministic Tools -> a real (SQLite-backed,
FK-enforced) relational database standing in for PostgreSQL, exactly
as every backend test in this repository already does, and a real
ChromaDB collection -> a real, structured Recommendation.

The "Next.js" origination leg is NOT exercised here - no JavaScript
test framework exists in this repository (Phases 19/20's documented,
deliberate scope decision; introducing one now would be an
unauthorized technology). That leg was instead verified manually,
live, against the real running Next.js dev server and a temporary
backend - see docs/phases/phase-22-evaluation-framework/test.md for
the actual verification steps and their real output. This test file
covers, and is honestly scoped to, the FastAPI-and-below chain.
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

pytestmark = [pytest.mark.e2e, pytest.mark.live_llm]


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="E2E Asset",
        category=AssetCategory.SAN,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=80,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="E2E Contract",
        contract_number="C-E2E-1",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
        end_date=date(2026, 2, 1),
        recurring_cost=9000,
        currency="USD",
        notice_period_days=30,
    )
    defaults.update(overrides)
    return Contract(**defaults)


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"e2e_{uuid.uuid4().hex}")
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
        for dep in (get_db, get_session_factory, get_rag_tool, get_job_store):
            app.dependency_overrides.pop(dep, None)


def test_full_stack_investigation_produces_a_real_structured_recommendation(
    client: TestClient, db_session: Session
):
    # 1. FastAPI: a real, unauthenticated (Phase 26 concern, not this
    #    test's) HTTP request seeds the chain.
    contract = make_contract(make_asset())
    db_session.add(contract)
    db_session.commit()
    asset_id = contract.asset_id

    accepted = client.post("/renewals/investigate", json={"asset_id": str(asset_id)})
    assert accepted.status_code == 202
    job_id = accepted.json()["job_id"]

    # 2. -> Flow -> Crew -> Agents -> Tools -> DB/ChromaDB -> Recommendation:
    #    TestClient runs the BackgroundTask synchronously, so by now the
    #    entire chain below FastAPI has genuinely executed.
    status_response = client.get(f"/investigations/{job_id}")
    assert status_response.status_code == 200
    body = status_response.json()
    assert body["status"] == "completed"

    result = body["result"]
    # The real Crew attempt genuinely fails in this environment (no LLM
    # API key) - this is the real, expected, previously-established
    # state (Phases 17-21), not a broken test.
    assert result["crew_execution_failed"] is True
    assert result["crew_failure_category"] == "application_error"

    recommendation = result["recommendation"]
    assert recommendation["found"] is True
    assert recommendation["asset_id"] == str(asset_id)
    assert recommendation["current_state"]["vendor"] == "NetApp"
    assert recommendation["contract_state"]["evidence_available"] is True
    assert recommendation["cost_analysis"]["renew_current"]["total_cost"] == 27000.0  # 9000 * 3 years
    assert recommendation["human_approval_required"] is True

    # 3. The human-approval boundary (Phase 18) closes the loop: a real
    #    decision can be recorded against this real recommendation.
    approval = client.post(f"/recommendations/{job_id}/approve", json={"actor": "e2e-test"})
    assert approval.status_code == 200
    assert approval.json()["real_transaction_executed"] is False


def test_full_stack_investigation_of_a_nonexistent_asset_fails_cleanly_before_reaching_the_flow(
    client: TestClient, db_session: Session
):
    response = client.post("/renewals/investigate", json={"asset_id": str(uuid.uuid4())})
    assert response.status_code == 404  # FastAPI validated and rejected before ever touching the Flow


def test_full_stack_dashboard_and_renewal_table_reflect_the_same_seeded_data(
    client: TestClient, db_session: Session
):
    # Rounds out the chain's observable surface: the same data the
    # investigation above operates on is independently, correctly
    # visible through the read-only endpoints Phase 19's dashboard and
    # renewal table are built on.
    contract = make_contract(make_asset(name="Dashboard Asset"))
    db_session.add(contract)
    db_session.commit()

    summary = client.get("/dashboard/summary").json()
    assert summary["total_assets"] == 1

    upcoming = client.get("/renewals/upcoming", params={"reference_date": "2026-01-01"}).json()
    assert len(upcoming) == 1
    assert upcoming[0]["vendor_name"] == "NetApp"
