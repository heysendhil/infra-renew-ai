"""Task 9.3 — Capacity evaluation.

Master file requirement: "Test low utilization, high utilization,
rapid growth, no history, missing capacity and invalid metrics."

Same scope note as Phases 6-8: no LLM is available, so these exercise
the deterministic CapacityTool layer.
"""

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
pytestmark = [pytest.mark.agent, pytest.mark.integration]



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


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def tool(db_session: Session) -> CapacityTool:
    return CapacityTool(session_factory=lambda: db_session)


# --- Low utilization ---------------------------------------------------------------


def test_scenario_low_utilization(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_usable=200, capacity_utilized=15)  # 7.5%
    seed(db_session, asset)

    result = tool.get_utilization(db_session, asset.id)

    assert result["utilization_percent"] == 7.5
    assert result["utilization_percent"] < 30  # cost-optimization-candidate territory


# --- High utilization ----------------------------------------------------------------


def test_scenario_high_utilization(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_usable=200, capacity_utilized=190)  # 95%
    seed(db_session, asset)

    result = tool.get_utilization(db_session, asset.id)

    assert result["utilization_percent"] == 95.0
    assert result["utilization_percent"] >= 85  # high-utilization territory


# --- Rapid growth (via the pure calculation, given explicit data points) -----------------


def test_scenario_rapid_growth_via_calculate_growth_rate(tool: CapacityTool):
    # 100 -> 180 in one period is genuinely rapid growth; the Tool
    # computes it correctly when given real data points, even though
    # no historical DB series exists to source them from automatically.
    rate = tool.calculate_growth_rate(previous_value=100, current_value=180)

    assert rate == pytest.approx(0.8)


# --- No history --------------------------------------------------------------------------


def test_scenario_no_history_is_explicit_not_fabricated(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_total=300, capacity_usable=270, capacity_utilized=150)
    seed(db_session, asset)

    result = tool.get_historical_growth(db_session, asset.id)

    assert result["evidence_available"] is False
    assert result["history"] == []


# --- Missing capacity ----------------------------------------------------------------------


def test_scenario_missing_capacity_data(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    current = tool.get_current_capacity(db_session, asset.id)
    utilization = tool.get_utilization(db_session, asset.id)

    assert current["evidence_available"] is False
    assert utilization["evidence_available"] is False


def test_scenario_missing_asset_entirely(tool: CapacityTool, db_session: Session):
    assert tool.get_current_capacity(db_session, uuid.uuid4()) is None


# --- Invalid metrics -------------------------------------------------------------------------


def test_scenario_invalid_asset_id(tool: CapacityTool):
    result = tool._run(operation="get_current_capacity", asset_id="not-a-real-uuid")
    assert "error" in result


def test_scenario_invalid_growth_rate_inputs_zero_previous(tool: CapacityTool):
    result = tool._run(operation="calculate_growth_rate", previous_value=0, current_value=100)
    assert "error" in result


def test_scenario_invalid_forecast_negative_periods(tool: CapacityTool):
    result = tool._run(
        operation="forecast_capacity", current_value=100, growth_rate_per_period=0.1, periods_ahead=-1
    )
    assert "error" in result


def test_scenario_zero_usable_capacity_does_not_divide_by_zero(tool: CapacityTool, db_session: Session):
    asset = make_asset(capacity_usable=0, capacity_utilized=0)
    seed(db_session, asset)

    result = tool.get_utilization(db_session, asset.id)

    assert result["utilization_percent"] is None
    assert result["evidence_available"] is False
