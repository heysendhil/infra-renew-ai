"""Task 16.2 — Crew evaluation.

Master file (Task 16.2): "Test a complete renewal investigation.
Validate agent handoffs, context, output, evidence, errors and
missing data."

No LLM API key is configured, so the live, LLM-mediated part of
"agent handoffs" (an upstream Agent's generated text actually shaping
a downstream Agent's live reasoning during `Crew.kickoff()`) is not
tested here - documented in
docs/phases/phase-16-renewal-management-crew/understanding.md as an
explicit judgment call, not silently resolved. "Handoffs"/"context"
in the sense of real, inspectable Crew/Task wiring IS verified
structurally in test_renewal_management_crew.py.

This file covers what remains genuinely, deterministically testable
without an LLM: "output, evidence, errors and missing data" for a
complete renewal investigation, by directly composing the same 10
Tools the Crew's 10 Agents wrap, in the same sequence, against one
seeded asset - exactly the deterministic backbone a live Crew run
would rely on for every fact it cites. Real SQLite DB (via the shared
`db_session` fixture) + real ChromaDB (via a populated
`chromadb.EphemeralClient()`) - genuine data flow, no mocking.
"""

import uuid
from datetime import date

import chromadb
import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.capacity_tool import CapacityTool
from app.tools.contract_tool import ContractTool
from app.tools.cost_optimization_tool import CostOptimizationTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool
from app.tools.risk_assessment_tool import RiskAssessmentTool
from app.tools.vendor_communication_tool import VendorCommunicationTool
from app.tools.vendor_tool import VendorTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.crew, pytest.mark.integration]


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
    collection = client.get_or_create_collection(name=f"crew_eval_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


def _run_investigation(db_session: Session, rag_tool: RAGTool, asset_id: uuid.UUID, **cost_assumptions) -> dict:
    """Deterministically walk the same 10-step sequence the Crew's Agents wrap,
    for one asset, and return every step's real output - the genuine backbone
    of "a complete renewal investigation" (Task 16.2)."""
    asset_tool = AssetInventoryTool(session_factory=lambda: db_session)
    contract_tool = ContractTool(session_factory=lambda: db_session)
    renewal_tool = RenewalMonitoringTool(session_factory=lambda: db_session)
    capacity_tool = CapacityTool(session_factory=lambda: db_session)
    vendor_tool = VendorTool(session_factory=lambda: db_session)
    risk_tool = RiskAssessmentTool(session_factory=lambda: db_session, rag_tool=rag_tool)
    cost_tool = CostOptimizationTool(session_factory=lambda: db_session)
    recommendation_tool = RenewalRecommendationTool(
        session_factory=lambda: db_session, rag_tool=rag_tool, risk_tool=risk_tool, cost_tool=cost_tool
    )
    communication_tool = VendorCommunicationTool(session_factory=lambda: db_session)

    asset = asset_tool.get_asset_details(db_session, asset_id)
    contracts = contract_tool.search_contracts(db_session, asset_id=asset_id)
    primary_contract = contracts[0] if contracts else None
    renewal = (
        renewal_tool.renewal_window(db_session, uuid.UUID(primary_contract["id"]), REFERENCE_DATE)
        if primary_contract
        else None
    )
    capacity = capacity_tool.get_utilization(db_session, asset_id)
    vendor = vendor_tool.get_vendor(db_session, asset["vendor"]) if asset else None
    policy = rag_tool.search_knowledge("minimum notice period required before contract renewal deadline")
    risk = risk_tool.assess_risk(db_session, asset_id, REFERENCE_DATE)
    cost = cost_tool.compare_options(db_session, asset_id, years=3, **cost_assumptions)
    recommendation = recommendation_tool.build_recommendation(
        db_session, asset_id, reference_date=REFERENCE_DATE, **cost_assumptions
    )
    communication = communication_tool.draft_message(db_session, asset_id, "renewal_pricing_request")

    return {
        "asset": asset,
        "contracts": contracts,
        "renewal": renewal,
        "capacity": capacity,
        "vendor": vendor,
        "policy": policy,
        "risk": risk,
        "cost": cost,
        "recommendation": recommendation,
        "communication": communication,
    }


def test_complete_investigation_strong_evidence_asset_all_ten_steps_produce_real_output(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=60)
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = _run_investigation(db_session, populated_rag_tool, asset.id, replacement_purchase_cost=60000)

    # Output: every step produced a real, structured result.
    assert result["asset"]["name"] == "Critical SAN"
    assert len(result["contracts"]) == 1
    assert result["renewal"]["renewal_window"] == ">120 days"  # 2026-01-01 -> 2026-06-01 is 151 days out
    assert result["capacity"]["utilization_percent"] == 60.0
    assert result["vendor"]["evidence_available"] is True
    assert len(result["policy"]) > 0
    assert result["risk"]["found"] is True
    assert result["cost"]["found"] is True
    assert result["recommendation"]["found"] is True
    assert result["communication"]["found"] is True

    # Evidence: consistent facts flow through every step (same vendor,
    # same contract, same asset) - no step disagrees with another.
    assert result["communication"]["vendor_name"] == result["asset"]["vendor"] == "NetApp"
    assert result["recommendation"]["risk"]["asset_context"]["vendor"] == "NetApp"

    # Human approval: never bypassed, even for a fully-evidenced investigation.
    assert result["recommendation"]["human_approval_required"] is True
    assert result["communication"]["status"] == "DRAFT — HUMAN REVIEW REQUIRED"


def test_complete_investigation_missing_data_asset_no_contract_no_capacity(
    db_session: Session, populated_rag_tool: RAGTool
):
    # Errors and missing data: an asset with none of the optional data
    # populated should flow through all 10 steps without a crash and
    # without any step fabricating a substitute value.
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = _run_investigation(db_session, populated_rag_tool, asset.id)

    assert result["contracts"] == []
    assert result["renewal"] is None  # no contract to compute a renewal window from
    assert result["capacity"]["evidence_available"] is False
    assert result["risk"]["risk_factors"]["contract"]["evidence_available"] is False
    assert result["cost"]["options"]["renew_current"]["evidence_available"] is False
    assert result["recommendation"]["contract_state"]["evidence_available"] is False
    assert result["recommendation"]["human_approval_required"] is True  # invariant holds even here
    assert result["communication"]["evidence_available"] is False  # no contract to draft a renewal request from
    assert result["communication"]["status"] == "DRAFT — HUMAN REVIEW REQUIRED"


def test_complete_investigation_missing_asset_every_tool_reports_not_found_consistently(
    db_session: Session, populated_rag_tool: RAGTool
):
    missing_asset_id = uuid.uuid4()

    asset_tool = AssetInventoryTool(session_factory=lambda: db_session)
    risk_tool = RiskAssessmentTool(session_factory=lambda: db_session, rag_tool=populated_rag_tool)
    cost_tool = CostOptimizationTool(session_factory=lambda: db_session)
    recommendation_tool = RenewalRecommendationTool(
        session_factory=lambda: db_session, rag_tool=populated_rag_tool, risk_tool=risk_tool, cost_tool=cost_tool
    )
    communication_tool = VendorCommunicationTool(session_factory=lambda: db_session)

    assert asset_tool.get_asset_details(db_session, missing_asset_id) is None
    assert risk_tool.assess_risk(db_session, missing_asset_id) is None
    assert cost_tool.compare_options(db_session, missing_asset_id) is None
    assert recommendation_tool.build_recommendation(db_session, missing_asset_id) is None
    assert communication_tool.draft_message(db_session, missing_asset_id, "upgrade_inquiry") is None


def test_complete_investigation_conflicting_policy_evidence_surfaces_through_full_chain(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    result = _run_investigation(db_session, populated_rag_tool, asset.id)

    # The Phase 11 conflicting renewal-notice documents surface all
    # the way through Risk and into the final Recommendation's
    # evidence field - not silently dropped or resolved anywhere along
    # the 10-step chain.
    assert result["risk"]["risk_factors"]["policy"]["multiple_sources_conflict_possible"] is True
    assert result["recommendation"]["evidence"]["conflicting_evidence_detected"] is True


def test_complete_investigation_is_deterministic_across_repeated_runs(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=8000)
    seed(db_session, contract)

    first = _run_investigation(db_session, populated_rag_tool, asset.id)
    second = _run_investigation(db_session, populated_rag_tool, asset.id)

    assert first["recommendation"] == second["recommendation"]
    assert first["communication"] == second["communication"]
