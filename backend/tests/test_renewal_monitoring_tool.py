"""Tests for RenewalMonitoringTool."""

import uuid
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]


REFERENCE_DATE = date(2026, 1, 1)


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Monitoring Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Monitoring Contract",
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
def tool(db_session: Session) -> RenewalMonitoringTool:
    return RenewalMonitoringTool(session_factory=lambda: db_session)


def test_days_to_expiry_computed_from_contract_end_date(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 2, 1))
    seed(db_session, contract)

    result = tool.days_to_expiry(db_session, contract.id, REFERENCE_DATE)

    assert result["days_to_expiry"] == 31
    assert result["evidence_available"] is True


def test_days_to_expiry_missing_end_date_reports_unavailable(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=None)
    seed(db_session, contract)

    result = tool.days_to_expiry(db_session, contract.id, REFERENCE_DATE)

    assert result["evidence_available"] is False
    assert result["days_to_expiry"] is None


def test_notice_deadline_computed(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 6, 1), notice_period_days=30)
    seed(db_session, contract)

    result = tool.notice_deadline(db_session, contract.id)

    assert result["notice_deadline"] == "2026-05-02"
    assert result["evidence_available"] is True


def test_notice_deadline_missing_notice_period_reports_unavailable(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 6, 1), notice_period_days=None)
    seed(db_session, contract)

    result = tool.notice_deadline(db_session, contract.id)

    assert result["evidence_available"] is False


def test_renewal_window_classification(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 1, 15))  # 14 days out
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["renewal_window"] == "<30 days"
    assert result["days_to_expiry"] == 14


def test_renewal_window_missing_end_date(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=None)
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["evidence_available"] is False


def test_missing_contract_returns_none_for_all_operations(tool: RenewalMonitoringTool, db_session: Session):
    missing_id = uuid.uuid4()

    assert tool.days_to_expiry(db_session, missing_id, REFERENCE_DATE) is None
    assert tool.notice_deadline(db_session, missing_id) is None
    assert tool.renewal_window(db_session, missing_id, REFERENCE_DATE) is None


def test_run_defaults_reference_date_to_today_when_omitted(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date.today())
    seed(db_session, contract)

    result = tool._run(operation="days_to_expiry", contract_id=str(contract.id))

    assert result["found"] is True
    assert result["result"]["days_to_expiry"] == 0


def test_run_with_explicit_reference_date_is_deterministic(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 3, 1))
    seed(db_session, contract)

    first = tool._run(operation="days_to_expiry", contract_id=str(contract.id), reference_date="2026-01-01")
    second = tool._run(operation="days_to_expiry", contract_id=str(contract.id), reference_date="2026-01-01")

    assert first == second == {"found": True, "result": {"contract_id": str(contract.id), "days_to_expiry": 59, "evidence_available": True}}


def test_run_configurable_boundaries(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 2, 15))  # 45 days from 2026-01-01
    seed(db_session, contract)

    default_result = tool._run(operation="renewal_window", contract_id=str(contract.id), reference_date="2026-01-01")
    custom_result = tool._run(
        operation="renewal_window",
        contract_id=str(contract.id),
        reference_date="2026-01-01",
        urgent_boundary=50,
        high_boundary=90,
        medium_boundary=180,
    )

    assert default_result["result"]["renewal_window"] == "31-60 days"
    assert custom_result["result"]["renewal_window"] == "<30 days"


def test_run_missing_contract_reports_not_found(tool: RenewalMonitoringTool):
    result = tool._run(operation="days_to_expiry", contract_id=str(uuid.uuid4()), reference_date="2026-01-01")
    assert result == {"found": False, "result": None}


def test_run_invalid_contract_id_is_a_controlled_error(tool: RenewalMonitoringTool):
    result = tool._run(operation="days_to_expiry", contract_id="not-a-uuid")
    assert "error" in result


def test_tool_is_a_genuine_crewai_basetool():
    from crewai.tools import BaseTool

    assert issubclass(RenewalMonitoringTool, BaseTool)
