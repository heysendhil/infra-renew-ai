"""Task 14.2 — Recommendation evaluation.

Master file (Task 14.2): "Test strong evidence, weak evidence, missing
evidence, conflicting evidence, high-risk and low-risk assets." Each
of these six named cases gets its own scenario below, exercising
RenewalRecommendationTool - fully deterministic and directly testable
(no LLM required, unlike the Agent's actual recommendation narrative
in Task 14.1).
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

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent, pytest.mark.integration]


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
    collection = client.get_or_create_collection(name=f"reco_eval_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def tool(db_session: Session, populated_rag_tool: RAGTool) -> RenewalRecommendationTool:
    return RenewalRecommendationTool(session_factory=lambda: db_session, rag_tool=populated_rag_tool)


def test_scenario_strong_evidence_full_asset_contract_capacity_cost_data(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=50)
    contract = make_contract(asset, recurring_cost=10000, currency="USD", end_date=date(2027, 1, 1))
    seed(db_session, contract)

    result = tool.build_recommendation(
        db_session, asset.id, reference_date=REFERENCE_DATE, replacement_purchase_cost=60000
    )

    assert result["current_state"]["capacity_evidence_available"] is True
    assert result["contract_state"]["evidence_available"] is True
    assert result["cost_analysis"]["renew_current"]["evidence_available"] is True
    assert result["evidence"]["risk_missing_evidence_factors"] == []
    assert result["human_approval_required"] is True


def test_scenario_weak_evidence_asset_only_no_contract_no_capacity(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["current_state"]["capacity_evidence_available"] is False
    assert result["contract_state"]["evidence_available"] is False
    assert "capacity" in result["evidence"]["risk_missing_evidence_factors"]
    assert "contract" in result["evidence"]["risk_missing_evidence_factors"]
    # Still a valid, honest structured result - never fabricated data
    # in place of the missing evidence.
    assert result["found"] is True


def test_scenario_missing_evidence_no_cost_assumptions_supplied(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)  # no contract at all

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    cost_missing = result["evidence"]["cost_missing_options"]
    assert "renew_current" in cost_missing
    assert "replace" in cost_missing
    assert "migration" in cost_missing
    assert result["cost_analysis"]["renew_current"]["total_cost"] is None


def test_scenario_conflicting_evidence_policy_documents_disagree(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["evidence"]["conflicting_evidence_detected"] is True
    assert len(result["evidence"]["policy_sources"]) >= 2


def test_scenario_high_risk_asset_production_eol_high_utilization(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset(
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.END_OF_LIFE,
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=95,
    )
    contract = make_contract(asset, recurring_cost=10000, currency="USD", end_date=date(2026, 1, 10))
    seed(db_session, contract)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    risk = result["risk"]
    assert risk["business_criticality"]["is_production"] is True
    assert risk["lifecycle"]["is_end_of_life"] is True
    assert risk["capacity"]["is_high_utilization"] is True
    assert risk["renewal_timing"]["renewal_window"] == "<30 days"
    assert result["human_approval_required"] is True  # even for a critical asset - never auto-approved


def test_scenario_low_risk_asset_non_production_active_low_utilization(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset(
        environment=Environment.DEVELOPMENT,
        lifecycle_status=LifecycleStatus.ACTIVE,
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=10,
    )
    contract = make_contract(asset, recurring_cost=5000, currency="USD", end_date=date(2028, 1, 1))
    seed(db_session, contract)

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    risk = result["risk"]
    assert risk["business_criticality"]["is_production"] is False
    assert risk["lifecycle"]["is_end_of_life"] is False
    assert risk["capacity"]["is_high_utilization"] is False
    assert risk["renewal_timing"]["renewal_window"] == ">120 days"
    assert result["human_approval_required"] is True  # even for a low-risk asset - never auto-approved
