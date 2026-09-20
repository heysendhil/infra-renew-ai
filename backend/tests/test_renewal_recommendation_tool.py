"""Tests for RenewalRecommendationTool (Task 14.1).

Combines Asset/Contract/Capacity/Vendor/RAG/Risk/Cost evidence for one
asset. DB-backed factors use the shared `db_session` fixture; the RAG/
Risk policy evidence uses a real ChromaDB EphemeralClient populated
from the actual knowledge/ documents - genuine retrieval, not mocked,

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration, pytest.mark.mcp]

same as Phases 11-12.
"""

import uuid
from datetime import date

import chromadb
import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.tools.rag_tool import RAGTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool

REFERENCE_DATE = date(2026, 1, 1)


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


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"reco_tool_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def empty_rag_tool():
    # Phase 27: isolates the NEW external-storage-platform conflict path
    # from the pre-existing internal conflicting-policy-documents path
    # (which the default, populated knowledge base always triggers) -
    # see test_conflicting_evidence_detected_from_an_external_source_alone.
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"reco_tool_empty_{uuid.uuid4().hex}")
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def tool(db_session: Session, populated_rag_tool: RAGTool) -> RenewalRecommendationTool:
    return RenewalRecommendationTool(session_factory=lambda: db_session, rag_tool=populated_rag_tool)


def test_missing_asset_returns_none(tool: RenewalRecommendationTool, db_session: Session):
    assert tool.build_recommendation(db_session, uuid.uuid4()) is None


def test_all_named_fields_present(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD", end_date=date(2026, 6, 1))
    seed(db_session, contract)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["found"] is True
    for field in (
        "asset",
        "current_state",
        "contract_state",
        "risk",
        "evidence",
        "options",
        "cost_analysis",
        "assumptions",
        "recommended_next_action",
        "human_approval_required",
    ):
        assert field in result


def test_human_approval_required_is_always_true(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["human_approval_required"] is True


def test_recommended_next_action_never_invented_by_the_tool(tool: RenewalRecommendationTool, db_session: Session):
    # The Tool layer never proposes a next action - only an Agent's
    # real LLM reasoning may do that (Task 14.1's actual
    # recommendation step, untested without an LLM API key).
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["recommended_next_action"] is None


def test_current_state_reflects_real_asset_and_capacity(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=75)
    seed(db_session, asset)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    state = result["current_state"]
    assert state["category"] == "storage_array"
    assert state["utilization_percent"] == 75.0
    assert state["capacity_evidence_available"] is True


def test_contract_state_reflects_real_contract(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 3, 1), status=ContractStatus.ACTIVE)
    seed(db_session, contract)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    state = result["contract_state"]
    assert state["evidence_available"] is True
    assert state["end_date"] == "2026-03-01"


def test_contract_state_missing_contract_reports_unavailable(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["contract_state"]["evidence_available"] is False
    assert result["contract_state"]["contract_id"] is None


def test_risk_field_reuses_risk_assessment_tool_factors(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_LIFE)
    seed(db_session, asset)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["risk"]["lifecycle"]["is_end_of_life"] is True


def test_cost_analysis_reuses_cost_optimization_tool_options(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = tool.build_recommendation(db_session, asset.id, years=3, reference_date=REFERENCE_DATE)

    assert result["cost_analysis"]["renew_current"]["total_cost"] == 30000
    assert set(result["options"]) == {"renew_current", "renew_plus_expansion", "replace", "migration"}


def test_evidence_field_aggregates_missing_evidence_and_conflicts(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)  # no contract, no capacity data

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    evidence = result["evidence"]
    assert "contract" in evidence["risk_missing_evidence_factors"]
    assert "renew_current" in evidence["cost_missing_options"]
    assert evidence["conflicting_evidence_detected"] is True  # real conflicting renewal-notice docs


def test_conflicting_evidence_detected_from_an_external_source_alone(
    empty_rag_tool: RAGTool, db_session: Session
):
    # Phase 27: with NO internal policy-document conflict (empty_rag_tool)
    # a real external-storage-platform disagreement (SN-STORAGE-002's
    # fixed 91.0 utilization vs. this asset's internal 50.0) is, on its
    # own, enough to set conflicting_evidence_detected - proving the new
    # OR-condition genuinely contributes, not just riding along with the
    # pre-existing policy-document conflict.
    reco_tool = RenewalRecommendationTool(session_factory=lambda: db_session, rag_tool=empty_rag_tool)
    asset = make_asset(serial_number="SN-STORAGE-002", capacity_total=100, capacity_usable=100, capacity_utilized=50)
    seed(db_session, asset)

    result = reco_tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["evidence"]["conflicting_evidence_detected"] is True
    assert result["risk"]["capacity"]["external_conflict_detected"] is True


def test_assumptions_aggregate_cost_option_assumptions(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.build_recommendation(
        db_session, asset.id, reference_date=REFERENCE_DATE, replacement_purchase_cost=60000
    )

    assert any("replacement_purchase_cost=60000" in a for a in result["assumptions"])


def test_run_dispatches_build_recommendation(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=5000, currency="USD")
    seed(db_session, contract)

    result = tool._run(asset_id=str(asset.id), reference_date=REFERENCE_DATE.isoformat())

    assert result["found"] is True
    assert result["human_approval_required"] is True


def test_run_missing_asset_reports_found_false(tool: RenewalRecommendationTool, db_session: Session):
    missing_id = str(uuid.uuid4())
    result = tool._run(asset_id=missing_id)
    assert result == {"found": False, "asset_id": missing_id}


def test_run_invalid_asset_id_returns_controlled_error(tool: RenewalRecommendationTool, db_session: Session):
    result = tool._run(asset_id="not-a-uuid")
    assert "error" in result


def test_tool_is_deterministic_for_same_inputs(tool: RenewalRecommendationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD", end_date=date(2026, 6, 1))
    seed(db_session, contract)

    first = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)
    second = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert first == second
