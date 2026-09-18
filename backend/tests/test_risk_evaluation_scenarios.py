"""Task 12.2 — Risk evaluation.

Master file (Task 12.2): "Test critical asset, low-risk asset,
expiring contract, EOL asset, high utilization, missing evidence and
conflicting evidence." Each of these seven named cases gets its own
scenario below, exercising RiskAssessmentTool - fully deterministic
and directly testable (no LLM required, unlike the Agent's actual
reasoning in Task 12.1).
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
from app.tools.risk_assessment_tool import RiskAssessmentTool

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
    collection = client.get_or_create_collection(name=f"risk_eval_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def empty_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"risk_eval_empty_{uuid.uuid4().hex}")
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def tool(db_session: Session, populated_rag_tool: RAGTool) -> RiskAssessmentTool:
    return RiskAssessmentTool(session_factory=lambda: db_session, rag_tool=populated_rag_tool)


def test_scenario_critical_asset_production_eol_high_utilization_expiring_soon(
    tool: RiskAssessmentTool, db_session: Session
):
    # A worst-case combination across multiple factors: production,
    # end-of-life, 92% utilized, contract expiring in 12 days.
    asset = make_asset(
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.END_OF_LIFE,
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=92,
    )
    contract = make_contract(asset, end_date=date(2026, 1, 13), notice_period_days=30)
    seed(db_session, contract)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)
    factors = result["risk_factors"]

    assert factors["business_criticality"]["is_production"] is True
    assert factors["lifecycle"]["is_end_of_life"] is True
    assert factors["capacity"]["is_high_utilization"] is True
    assert factors["renewal_timing"]["renewal_window"] == "<30 days"
    assert result["missing_evidence_factors"] == []


def test_scenario_low_risk_asset_non_production_active_low_utilization_far_from_expiry(
    tool: RiskAssessmentTool, db_session: Session
):
    asset = make_asset(
        environment=Environment.DEVELOPMENT,
        lifecycle_status=LifecycleStatus.ACTIVE,
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=10,
    )
    contract = make_contract(asset, end_date=date(2027, 6, 1), notice_period_days=30)
    seed(db_session, contract)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)
    factors = result["risk_factors"]

    assert factors["business_criticality"]["is_production"] is False
    assert factors["lifecycle"]["is_end_of_life"] is False
    assert factors["capacity"]["is_high_utilization"] is False
    assert factors["renewal_timing"]["renewal_window"] == ">120 days"


def test_scenario_expiring_contract_inside_notice_window(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 1, 20), notice_period_days=30)  # 19 days out
    seed(db_session, contract)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["renewal_timing"]
    assert factor["evidence_available"] is True
    assert factor["days_to_expiry"] == 19
    assert factor["renewal_window"] == "<30 days"


def test_scenario_eol_asset_flag_real_no_fabricated_date(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_LIFE)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["lifecycle"]
    assert factor["is_end_of_life"] is True
    # No eol_date column exists anywhere in the schema (documented gap,
    # same as Phase 10's VendorTool) - never fabricated here either.
    assert factor["eol_date_evidence_available"] is False


def test_scenario_high_utilization_asset_flagged(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=95)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["utilization_percent"] == 95.0
    assert factor["is_high_utilization"] is True


def test_scenario_missing_evidence_asset_with_no_capacity_no_contract(
    tool: RiskAssessmentTool, db_session: Session
):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert set(result["missing_evidence_factors"]) == {"capacity", "contract", "renewal_timing"}
    assert result["risk_factors"]["capacity"]["utilization_percent"] is None
    assert result["risk_factors"]["contract"]["primary_contract"] is None
    assert result["risk_factors"]["renewal_timing"]["renewal_window"] is None


def test_scenario_missing_evidence_empty_knowledge_base(db_session: Session, empty_rag_tool: RAGTool):
    tool = RiskAssessmentTool(session_factory=lambda: db_session, rag_tool=empty_rag_tool)
    asset = make_asset()
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert "policy" in result["missing_evidence_factors"]
    assert result["risk_factors"]["policy"]["evidence_available"] is False


def test_scenario_conflicting_evidence_policy_documents_disagree(tool: RiskAssessmentTool, db_session: Session):
    # The deliberately-conflicting renewal-notice-period document pair
    # from Phase 11 (60 days vs. 45/90 days) - RiskAssessmentTool
    # surfaces both sources and flags the possible conflict rather
    # than silently resolving it or picking one.
    asset = make_asset()
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["policy"]
    assert factor["multiple_sources_conflict_possible"] is True
    assert len(factor["sources"]) >= 2
    assert "renewal_policies/renewal-approval-policy.md" in factor["sources"]
    assert "renewal_policies/renewal-notice-timing-guide.md" in factor["sources"]
