"""Task 17.2 — Flow evaluation.

Master file (Task 17.2): "Test valid investigation, invalid asset,
missing contract, missing capacity, conflicting information, Crew
failure and LLM failure."

Unlike every other Agent/Crew-bearing phase, InfraRenewFlow's own
step orchestration (@start/@listen, typed state, kickoff(inputs=...))
needs NO LLM at all - only the nested Crew.kickoff() call inside the
"run_crew" step does. In this environment (no LLM API key configured),
that call reliably raises a REAL `ValueError("OPENAI_API_KEY is
required")` - used directly here to genuinely exercise Task 17.2's
"Crew failure" and "LLM failure" scenarios (the same real root cause
in this environment, not two different simulated failures - see
docs/phases/phase-17-crewai-flow/understanding.md).

Every test below runs the real `InfraRenewFlow.kickoff()` against a
real, in-memory SQLite database (the shared `db_session` fixture) and
a real, populated ChromaDB collection - genuine end-to-end execution,
no mocking of the Flow's own orchestration.
"""

import uuid
from datetime import date

import chromadb
import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.flow.infra_renew_flow import InfraRenewFlow, InfraRenewFlowState, _parse_asset_id
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.tools.rag_tool import RAGTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.flow, pytest.mark.live_llm, pytest.mark.mcp]


REFERENCE_DATE = date(2026, 1, 1)


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Critical SAN",
        category=AssetCategory.SAN,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Support Contract",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Contract(**defaults)


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"flow_eval_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def empty_rag_tool():
    # Phase 27: isolates the NEW external-storage-platform conflict path
    # from the pre-existing internal conflicting-policy-documents path.
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"flow_eval_empty_{uuid.uuid4().hex}")
    return RAGTool(collection_factory=lambda: collection)


def _build_flow(db_session: Session, rag_tool: RAGTool) -> InfraRenewFlow:
    return InfraRenewFlow(session_factory=lambda: db_session, rag_tool=rag_tool, reference_date=REFERENCE_DATE)


def test_parse_asset_id_valid_and_invalid():
    assert _parse_asset_id(str(uuid.uuid4())) is not None
    assert _parse_asset_id("not-a-uuid") is None
    assert _parse_asset_id("") is None


def test_flow_state_defaults_to_no_fabricated_result():
    state = InfraRenewFlowState()
    assert state.input_valid is False
    assert state.asset_found is False
    assert state.recommendation is None
    assert state.human_approval_required is True


def test_scenario_valid_investigation_completes_all_seven_steps(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=60)
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id), "replacement_purchase_cost": 60000})

    assert flow.state.input_valid is True
    assert flow.state.asset_found is True
    assert flow.state.stopped_at is None
    assert result["recommendation"]["found"] is True
    assert result["communication_draft"]["found"] is True
    assert result["human_approval_required"] is True
    # Phase 29: the Predictive Analyst's deterministic forecast reaches
    # the final result exactly like Recommendation/Communication do.
    assert result["predictive_intelligence"]["found"] is True
    assert "never guaranteed outcomes" in result["predictive_intelligence"]["disclaimer"]


def test_scenario_invalid_asset_stops_at_validate_input(db_session: Session, populated_rag_tool: RAGTool):
    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": "not-a-valid-uuid"})

    assert flow.state.input_valid is False
    assert flow.state.stopped_at == "validate_input"
    assert result["validation_error"] is not None
    # Downstream steps never ran a real lookup or crew attempt.
    assert flow.state.asset_found is False
    assert flow.state.crew_built is False
    assert result["recommendation"] is None
    assert result["human_approval_required"] is True  # boundary still enforced even on early stop


def test_scenario_asset_not_found_stops_at_load_data(db_session: Session, populated_rag_tool: RAGTool):
    flow = _build_flow(db_session, populated_rag_tool)
    missing_id = str(uuid.uuid4())

    result = flow.kickoff(inputs={"asset_id": missing_id})

    assert flow.state.input_valid is True
    assert flow.state.asset_found is False
    assert flow.state.stopped_at == "load_data"
    assert result["load_error"] == "asset not found"
    assert flow.state.crew_built is False
    assert result["recommendation"] is None


def test_scenario_missing_contract_completes_with_honest_evidence(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset()
    seed(db_session, asset)  # no contract

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert flow.state.stopped_at is None  # flow completes, does not crash
    assert result["recommendation"]["contract_state"]["evidence_available"] is False
    assert "contract" in result["recommendation"]["evidence"]["risk_missing_evidence_factors"]
    assert result["human_approval_required"] is True


def test_scenario_missing_capacity_completes_with_honest_evidence(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert result["recommendation"]["current_state"]["capacity_evidence_available"] is False
    assert "capacity" in result["recommendation"]["evidence"]["risk_missing_evidence_factors"]


def test_scenario_conflicting_information_flagged_in_final_result(
    db_session: Session, populated_rag_tool: RAGTool
):
    # The real, deliberately-conflicting renewal-notice-period documents
    # from Phase 11 surface all the way to the Flow's final result.
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert result["conflicting_evidence_detected"] is True


def test_scenario_external_mcp_conflict_surfaces_through_the_full_flow_to_safety_notices(
    db_session: Session, empty_rag_tool: RAGTool
):
    # Phase 27, end to end: no internal policy-document conflict
    # (empty_rag_tool) - only a real, genuine MCP client call to the real
    # local storage-platform server (SN-STORAGE-002's fixed 91.0
    # utilization vs. this asset's internal 50.0) - still reaches the
    # Flow's final, human-facing safety_notices via the same, pre-existing
    # Phase 23.3 message, unmodified.
    asset = make_asset(serial_number="SN-STORAGE-002", capacity_utilized=50, capacity_usable=100, capacity_total=100)
    seed(db_session, asset)

    flow = _build_flow(db_session, empty_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert result["conflicting_evidence_detected"] is True
    assert "Data conflict detected. Human validation required." in result["safety_notices"]


def test_scenario_crew_failure_and_llm_failure_are_genuinely_caught_and_recovered(
    db_session: Session, populated_rag_tool: RAGTool
):
    # No LLM API key is configured in this environment - this is a
    # REAL failure, not simulated. The Flow must catch it, record it
    # honestly, and still produce a complete final result via the
    # deterministic fallback rather than crashing.
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert flow.state.crew_built is True
    assert result["crew_built"] is True
    assert result["crew_kicked_off"] is False  # never succeeded - the real failure prevented it
    assert result["crew_execution_failed"] is True
    assert result["crew_error"] is not None
    assert "OPENAI_API_KEY" in result["crew_error"]
    # Recovery: the Flow did not crash and still produced a complete result.
    assert result["recommendation"] is not None
    assert result["communication_draft"] is not None


def test_human_approval_boundary_holds_across_every_scenario(db_session: Session, populated_rag_tool: RAGTool):
    asset = make_asset()
    seed(db_session, asset)

    flow = _build_flow(db_session, populated_rag_tool)
    valid_result = flow.kickoff(inputs={"asset_id": str(asset.id)})
    assert valid_result["human_approval_required"] is True

    invalid_flow = _build_flow(db_session, populated_rag_tool)
    invalid_result = invalid_flow.kickoff(inputs={"asset_id": "garbage"})
    assert invalid_result["human_approval_required"] is True


def test_flow_construction_does_not_require_an_llm_api_key(monkeypatch, db_session: Session, populated_rag_tool: RAGTool):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    flow = _build_flow(db_session, populated_rag_tool)

    assert isinstance(flow, InfraRenewFlow)
