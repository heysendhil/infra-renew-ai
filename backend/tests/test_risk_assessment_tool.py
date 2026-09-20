"""Tests for RiskAssessmentTool (Task 12.1).

Combines Asset/Contract/Capacity/Lifecycle/Business-Criticality/
Renewal-Timing/Vendor-State/Policy evidence for one asset. DB-backed
factors use the shared `db_session` fixture (SQLite, FK-enforced);
the Policy factor uses a real ChromaDB EphemeralClient populated from
the actual knowledge/ documents - genuine retrieval, not mocked.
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
from app.tools.risk_assessment_tool import HIGH_UTILIZATION_THRESHOLD_PERCENT, RiskAssessmentTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration, pytest.mark.mcp]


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
    collection = client.get_or_create_collection(name=f"risk_tool_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def empty_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"risk_tool_empty_{uuid.uuid4().hex}")
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def tool(db_session: Session, populated_rag_tool: RAGTool) -> RiskAssessmentTool:
    return RiskAssessmentTool(session_factory=lambda: db_session, rag_tool=populated_rag_tool)


def test_missing_asset_returns_none(tool: RiskAssessmentTool, db_session: Session):
    result = tool.assess_risk(db_session, uuid.uuid4())
    assert result is None


def test_all_eight_risk_factors_present(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["found"] is True
    assert set(result["risk_factors"]) == {
        "asset_context",
        "business_criticality",
        "lifecycle",
        "capacity",
        "contract",
        "renewal_timing",
        "vendor_state",
        "policy",
    }


def test_business_criticality_derives_from_environment_no_invented_field(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(environment=Environment.PRODUCTION)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["business_criticality"]
    assert factor["is_production"] is True
    assert factor["evidence_available"] is True
    assert "no dedicated business_criticality field" in factor["note"].lower()


def test_capacity_factor_flags_high_utilization(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=90)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["utilization_percent"] == 90.0
    assert factor["utilization_percent"] >= HIGH_UTILIZATION_THRESHOLD_PERCENT
    assert factor["is_high_utilization"] is True


def test_capacity_factor_missing_data_reports_unavailable_not_fabricated(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["evidence_available"] is False
    assert factor["utilization_percent"] is None
    assert factor["is_high_utilization"] is None
    assert "capacity" in result["missing_evidence_factors"]


# --- Phase 27: external storage-platform MCP cross-check ------------------


def test_capacity_factor_detects_a_real_external_conflict(tool: RiskAssessmentTool, db_session: Session):
    # SN-STORAGE-002's real, fixed external utilization (91.0, see
    # mcp_servers/storage_platform_server.py) deliberately disagrees with
    # this asset's internal figure - a genuine, deterministic MCP client
    # call, not a mock.
    asset = make_asset(
        serial_number="SN-STORAGE-002", capacity_total=100, capacity_usable=100, capacity_utilized=50
    )
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["utilization_percent"] == 50.0
    assert factor["external_storage_platform"]["evidence_available"] is True
    assert factor["external_storage_platform"]["utilization_percent"] == 91.0
    assert factor["external_conflict_detected"] is True


def test_capacity_factor_no_conflict_when_external_and_internal_agree(tool: RiskAssessmentTool, db_session: Session):
    # SN-STORAGE-001's real external utilization is 62.5 - close enough
    # to an internal value of 60.0 that this is not flagged a conflict.
    asset = make_asset(
        serial_number="SN-STORAGE-001", capacity_total=100, capacity_usable=100, capacity_utilized=60
    )
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["external_storage_platform"]["evidence_available"] is True
    assert factor["external_conflict_detected"] is False


def test_capacity_factor_no_external_evidence_when_asset_has_no_serial_number(
    tool: RiskAssessmentTool, db_session: Session
):
    asset = make_asset(serial_number=None, capacity_total=100, capacity_usable=100, capacity_utilized=50)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["external_storage_platform"]["evidence_available"] is False
    assert factor["external_conflict_detected"] is False


def test_capacity_factor_no_external_evidence_when_serial_number_is_unrecognized(
    tool: RiskAssessmentTool, db_session: Session
):
    asset = make_asset(
        serial_number="SN-NOT-MONITORED", capacity_total=100, capacity_usable=100, capacity_utilized=50
    )
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["capacity"]
    assert factor["external_storage_platform"]["evidence_available"] is False
    assert factor["external_conflict_detected"] is False


def test_contract_and_renewal_timing_factors_reflect_real_contract(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 2, 1), notice_period_days=30)
    seed(db_session, contract)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    contract_factor = result["risk_factors"]["contract"]
    assert contract_factor["evidence_available"] is True
    assert contract_factor["contract_count"] == 1
    assert contract_factor["primary_contract"]["end_date"] == "2026-02-01"

    timing_factor = result["risk_factors"]["renewal_timing"]
    assert timing_factor["evidence_available"] is True
    assert timing_factor["days_to_expiry"] == 31
    assert timing_factor["renewal_window"] == "31-60 days"


def test_no_contract_reports_contract_and_renewal_timing_unavailable(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["risk_factors"]["contract"]["evidence_available"] is False
    assert result["risk_factors"]["renewal_timing"]["evidence_available"] is False
    assert "contract" in result["missing_evidence_factors"]
    assert "renewal_timing" in result["missing_evidence_factors"]


def test_lifecycle_factor_reflects_end_of_life_status(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_LIFE)
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["lifecycle"]
    assert factor["lifecycle_status"] == "end_of_life"
    assert factor["is_end_of_life"] is True
    assert factor["eol_date_evidence_available"] is False  # no eol_date column exists - never fabricated


def test_vendor_state_factor_aggregates_across_vendor_assets(tool: RiskAssessmentTool, db_session: Session):
    asset_active = make_asset(name="Active One", vendor="Acme")
    asset_eol = make_asset(name="EOL One", vendor="Acme", lifecycle_status=LifecycleStatus.END_OF_LIFE)
    seed(db_session, asset_active, asset_eol)

    result = tool.assess_risk(db_session, asset_active.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["vendor_state"]
    assert factor["evidence_available"] is True
    assert factor["lifecycle_status_breakdown"] == {"active": 1, "end_of_life": 1}


def test_policy_factor_surfaces_conflicting_renewal_documents(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["policy"]
    assert factor["evidence_available"] is True
    assert "renewal_policies/renewal-approval-policy.md" in factor["sources"]
    assert "renewal_policies/renewal-notice-timing-guide.md" in factor["sources"]
    assert factor["multiple_sources_conflict_possible"] is True


def test_policy_factor_empty_knowledge_base_reports_unavailable(db_session: Session, empty_rag_tool: RAGTool):
    tool = RiskAssessmentTool(session_factory=lambda: db_session, rag_tool=empty_rag_tool)
    asset = make_asset()
    seed(db_session, asset)

    result = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["risk_factors"]["policy"]
    assert factor["evidence_available"] is False
    assert factor["sources"] == []
    assert "policy" in result["missing_evidence_factors"]


def test_run_dispatches_assess_risk(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool._run(asset_id=str(asset.id), reference_date=REFERENCE_DATE.isoformat())

    assert result["found"] is True
    assert result["asset_id"] == str(asset.id)


def test_run_missing_asset_reports_found_false(tool: RiskAssessmentTool, db_session: Session):
    missing_id = str(uuid.uuid4())
    result = tool._run(asset_id=missing_id)

    assert result == {"found": False, "asset_id": missing_id}


def test_run_invalid_asset_id_returns_controlled_error(tool: RiskAssessmentTool, db_session: Session):
    result = tool._run(asset_id="not-a-uuid")
    assert "error" in result


def test_tool_is_deterministic_for_same_inputs(tool: RiskAssessmentTool, db_session: Session):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=50)
    contract = make_contract(asset, end_date=date(2026, 6, 1), notice_period_days=45)
    seed(db_session, contract)

    first = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)
    second = tool.assess_risk(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert first == second
