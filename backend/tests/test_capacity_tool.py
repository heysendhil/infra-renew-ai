"""Tests for CapacityTool (Task 9.1)."""

import uuid

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.tools.capacity_tool import CapacityTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Capacity Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def tool(db_session: Session) -> CapacityTool:
    return CapacityTool(session_factory=lambda: db_session)


# --- get_current_capacity() -------------------------------------------------------


def test_get_current_capacity_available(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_total=100, capacity_usable=90, capacity_unit="TB")
    seed(db_session, asset)

    result = tool.get_current_capacity(db_session, asset.id)

    assert result["capacity_total"] == 100.0
    assert result["capacity_usable"] == 90.0
    assert result["evidence_available"] is True


def test_get_current_capacity_missing(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_total=None)
    seed(db_session, asset)

    result = tool.get_current_capacity(db_session, asset.id)

    assert result["evidence_available"] is False


# --- get_utilization() -------------------------------------------------------------


def test_get_utilization_low(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_usable=100, capacity_utilized=8)
    seed(db_session, asset)

    result = tool.get_utilization(db_session, asset.id)

    assert result["utilization_percent"] == 8.0
    assert result["evidence_available"] is True


def test_get_utilization_high(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_usable=100, capacity_utilized=92)
    seed(db_session, asset)

    result = tool.get_utilization(db_session, asset.id)

    assert result["utilization_percent"] == 92.0


def test_get_utilization_missing_capacity(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = tool.get_utilization(db_session, asset.id)

    assert result["evidence_available"] is False
    assert result["utilization_percent"] is None


# --- get_historical_growth() -----------------------------------------------------------


def test_get_historical_growth_always_reports_unavailable(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_total=500, capacity_usable=450, capacity_utilized=300)
    seed(db_session, asset)

    result = tool.get_historical_growth(db_session, asset.id)

    # Even for a fully-populated asset, no historical series exists
    # in this schema - the honest answer is always "unavailable".
    assert result["evidence_available"] is False
    assert result["history"] == []
    assert "no historical" in result["reason"].lower()


def test_get_historical_growth_missing_asset(tool: CapacityTool, db_session: Session):
    assert tool.get_historical_growth(db_session, uuid.uuid4()) is None


# --- calculate_growth_rate() / forecast_capacity() (pure, via the Tool) --------------------


def test_calculate_growth_rate_via_tool():
    tool = CapacityTool()
    assert tool.calculate_growth_rate(100, 180) == pytest.approx(0.8)


def test_forecast_capacity_via_tool():
    tool = CapacityTool()
    assert tool.forecast_capacity(100, 0.2, 2) == pytest.approx(140.0)


# --- _run() dispatch -----------------------------------------------------------------------


def test_run_get_current_capacity(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_total=200, capacity_unit="TB")
    seed(db_session, asset)

    result = tool._run(operation="get_current_capacity", asset_id=str(asset.id))

    assert result["found"] is True
    assert result["result"]["capacity_total"] == 200.0


def test_run_missing_asset_reports_not_found(tool: CapacityTool):
    result = tool._run(operation="get_utilization", asset_id=str(uuid.uuid4()))
    assert result == {"found": False, "result": None}


def test_run_calculate_growth_rate(tool: CapacityTool):
    result = tool._run(operation="calculate_growth_rate", previous_value=100, current_value=150, periods=1)
    assert result["growth_rate_per_period"] == 0.5


def test_run_calculate_growth_rate_missing_values_is_controlled_error(tool: CapacityTool):
    result = tool._run(operation="calculate_growth_rate", previous_value=100)
    assert "error" in result


def test_run_forecast_capacity(tool: CapacityTool):
    result = tool._run(
        operation="forecast_capacity", current_value=100, growth_rate_per_period=0.1, periods_ahead=3
    )
    assert result["forecast"] == pytest.approx(130.0)


def test_run_invalid_asset_id_is_controlled_error(tool: CapacityTool):
    result = tool._run(operation="get_current_capacity", asset_id="not-a-uuid")
    assert "error" in result


def test_run_zero_previous_value_is_controlled_error_not_crash(tool: CapacityTool):
    result = tool._run(operation="calculate_growth_rate", previous_value=0, current_value=50)
    assert "error" in result


def test_tool_is_a_genuine_crewai_basetool():
    from crewai.tools import BaseTool

    assert issubclass(CapacityTool, BaseTool)
