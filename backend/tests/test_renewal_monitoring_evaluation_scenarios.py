"""Phase 8 evaluation scenarios - normal, upcoming, due/expired, negative/error,
and deterministic-behavior cases for RenewalMonitoringTool, per this
session's Phase 8 testing requirements (normal renewal scenarios,
upcoming renewals, due/expired scenarios, negative/error cases,
deterministic behavior).

Same scope note as Phases 6/7: no LLM is available, so these exercise
the deterministic Tool layer the Renewal Monitoring Agent depends on.
"""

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
def tool(db_session: Session) -> RenewalMonitoringTool:
    return RenewalMonitoringTool(session_factory=lambda: db_session)


# --- Normal renewal scenario (healthy, far out) -----------------------------------


def test_scenario_normal_healthy_contract_far_from_expiry(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2027, 6, 1))  # ~1.5 years out
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["renewal_window"] == ">120 days"


# --- Upcoming renewals (various windows) -------------------------------------------


def test_scenario_upcoming_renewal_31_to_60_days(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 2, 15))  # 45 days out
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["renewal_window"] == "31-60 days"


def test_scenario_upcoming_renewal_61_to_120_days(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 3, 15))  # ~73 days out
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["renewal_window"] == "61-120 days"


def test_scenario_upcoming_renewal_urgent_under_30_days(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 1, 20))  # 19 days out
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["renewal_window"] == "<30 days"


# --- Due / expired -------------------------------------------------------------------


def test_scenario_due_today(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=REFERENCE_DATE)
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["days_to_expiry"] == 0
    assert result["renewal_window"] == "<30 days"


def test_scenario_expired_contract(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2025, 11, 1), status=ContractStatus.EXPIRED)  # 61 days ago
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["renewal_window"] == "expired"
    assert result["days_to_expiry"] < 0


# --- Negative / error cases -----------------------------------------------------------


def test_scenario_missing_contract(tool: RenewalMonitoringTool, db_session: Session):
    assert tool.renewal_window(db_session, uuid.uuid4(), REFERENCE_DATE) is None


def test_scenario_contract_missing_end_date_evidence(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=None)
    seed(db_session, contract)

    result = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert result["evidence_available"] is False
    assert result["renewal_window"] is None


def test_scenario_invalid_contract_id_via_run(tool: RenewalMonitoringTool):
    result = tool._run(operation="renewal_window", contract_id="malformed")
    assert "error" in result


# --- Deterministic behavior -------------------------------------------------------------


def test_scenario_deterministic_repeated_evaluation(tool: RenewalMonitoringTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 4, 1))
    seed(db_session, contract)

    first = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)
    second = tool.renewal_window(db_session, contract.id, REFERENCE_DATE)

    assert first == second
