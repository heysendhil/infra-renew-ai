"""Tests for PredictiveAnalyticsTool (Phase 29).

Combines Asset/Capacity/Contract/Vendor/Cost evidence for one asset,
via real deterministic Tool composition (the same pattern
`test_risk_assessment_tool.py`/`test_renewal_recommendation_tool.py`
establish) - DB-backed via the shared `db_session` fixture (SQLite,
FK-enforced). No LLM anywhere - every forecast is pure, deterministic
math over real facts and explicit, caller-supplied assumptions.
"""

from datetime import date, timedelta

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.tools.predictive_analytics_tool import PredictiveAnalyticsTool
from app.tools.risk_assessment_tool import HIGH_UTILIZATION_THRESHOLD_PERCENT

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]


REFERENCE_DATE = date(2026, 1, 1)


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Predictive Eval Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Predictive Eval Contract",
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
def tool(db_session: Session) -> PredictiveAnalyticsTool:
    return PredictiveAnalyticsTool(session_factory=lambda: db_session)


def test_forecast_reports_not_found_for_an_unknown_asset(tool: PredictiveAnalyticsTool, db_session: Session):
    import uuid

    result = tool.forecast(db_session, uuid.uuid4())
    assert result is None


def test_disclaimer_and_ai_generated_recommendation_are_always_present_and_hard_invariant(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=50)
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert "Forecasts are estimates" in result["disclaimer"]
    assert "never guaranteed outcomes" in result["disclaimer"]
    assert result["ai_generated_recommendation"] is None


# --- Capacity forecast -------------------------------------------------------


def test_capacity_forecast_unavailable_without_an_assumed_growth_rate_never_invents_one(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=50)
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["capacity_forecast"]
    assert factor["historical_fact"]["current_utilization_percent"] == 50.0
    assert factor["assumptions"]["assumed_annual_growth_percent"] is None
    assert factor["forecast"]["evidence_available"] is False


def test_capacity_forecast_projects_years_until_high_utilization_given_an_explicit_assumption(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=50)
    seed(db_session, asset)

    result = tool.forecast(
        db_session, asset.id, reference_date=REFERENCE_DATE, assumed_annual_growth_percent=5.0
    )

    factor = result["capacity_forecast"]
    assert factor["forecast"]["evidence_available"] is True
    assert factor["forecast"]["years_until_high_utilization"] == pytest.approx(
        (HIGH_UTILIZATION_THRESHOLD_PERCENT - 50.0) / 5.0
    )


def test_capacity_forecast_unavailable_with_no_internal_capacity_evidence(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE, assumed_annual_growth_percent=5.0)

    assert result["capacity_forecast"]["historical_fact"]["evidence_available"] is False
    assert result["capacity_forecast"]["forecast"]["evidence_available"] is False


# --- Lifecycle forecast -------------------------------------------------------


def test_lifecycle_forecast_unavailable_with_no_support_end_date(tool: PredictiveAnalyticsTool, db_session: Session):
    asset = make_asset(support_end_date=None)
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["lifecycle_forecast"]["historical_fact"]["evidence_available"] is False
    assert result["lifecycle_forecast"]["forecast"]["evidence_available"] is False


def test_lifecycle_forecast_computes_real_days_until_support_end(tool: PredictiveAnalyticsTool, db_session: Session):
    asset = make_asset(support_end_date=REFERENCE_DATE + timedelta(days=100))
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["lifecycle_forecast"]
    assert factor["forecast"]["evidence_available"] is True
    assert factor["forecast"]["days_until_support_end"] == 100
    assert factor["forecast"]["is_past_support_end"] is False


def test_lifecycle_forecast_detects_a_real_past_support_end_date(tool: PredictiveAnalyticsTool, db_session: Session):
    asset = make_asset(support_end_date=REFERENCE_DATE - timedelta(days=30))
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["lifecycle_forecast"]["forecast"]["is_past_support_end"] is True


# --- Renewal timing forecast --------------------------------------------------


def test_renewal_timing_forecast_unavailable_with_no_contract(tool: PredictiveAnalyticsTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["renewal_timing_forecast"]["historical_fact"]["evidence_available"] is False


def test_renewal_timing_forecast_projects_future_cycles_only_when_auto_renewal_is_true(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(
        asset,
        start_date=date(2025, 1, 1),
        end_date=date(2026, 1, 1),
        notice_period_days=30,
        auto_renewal=True,
    )
    seed(db_session, asset, contract)

    result = tool.forecast(
        db_session, asset.id, reference_date=REFERENCE_DATE, assumed_future_renewal_cycles=2
    )

    factor = result["renewal_timing_forecast"]
    assert factor["forecast"]["evidence_available"] is True
    assert factor["forecast"]["current_cycle_notice_deadline"] == "2025-12-02"
    assert len(factor["forecast"]["projected_future_notice_deadlines"]) == 2
    # A real, deterministic 1-year term (2025-01-01 -> 2026-01-01), repeated -
    # never a fabricated interval.
    assert factor["forecast"]["projected_future_notice_deadlines"][0] == "2026-12-02"


def test_renewal_timing_forecast_never_projects_future_cycles_without_auto_renewal(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(
        asset,
        start_date=date(2025, 1, 1),
        end_date=date(2026, 1, 1),
        notice_period_days=30,
        auto_renewal=False,
    )
    seed(db_session, asset, contract)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE, assumed_future_renewal_cycles=2)

    assert result["renewal_timing_forecast"]["forecast"]["projected_future_notice_deadlines"] == []


# --- Cost forecast -------------------------------------------------------------


def test_cost_forecast_unavailable_without_an_assumed_escalation_rate(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=1000.0, payment_frequency="annual")
    seed(db_session, asset, contract)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["cost_forecast"]
    assert factor["historical_fact"]["evidence_available"] is True
    assert factor["assumptions"]["assumed_annual_cost_escalation_percent"] is None
    assert factor["forecast"]["evidence_available"] is False


def test_cost_forecast_escalated_cost_is_strictly_greater_than_the_unescalated_baseline(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=1000.0, payment_frequency="annual")
    seed(db_session, asset, contract)

    result = tool.forecast(
        db_session, asset.id, reference_date=REFERENCE_DATE, years=3, assumed_annual_cost_escalation_percent=10.0
    )

    factor = result["cost_forecast"]
    assert factor["forecast"]["evidence_available"] is True
    assert factor["forecast"]["escalated_total_cost"] > factor["historical_fact"]["current_renew_total_cost"]


# --- Replacement risk forecast -------------------------------------------------


def test_replacement_risk_forecast_unavailable_with_no_contributing_evidence(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None, support_end_date=None)
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["replacement_risk_forecast"]["forecast"]["evidence_available"] is False
    assert result["replacement_risk_forecast"]["forecast"]["risk_level"] is None


def test_replacement_risk_forecast_high_when_support_already_ended(
    tool: PredictiveAnalyticsTool, db_session: Session
):
    asset = make_asset(support_end_date=REFERENCE_DATE - timedelta(days=1))
    seed(db_session, asset)

    result = tool.forecast(db_session, asset.id, reference_date=REFERENCE_DATE)

    factor = result["replacement_risk_forecast"]["forecast"]
    assert factor["risk_level"] == "high"
    assert "lifecycle_forecast" in factor["contributing_factors"]


def test_replacement_risk_forecast_low_when_evidence_is_far_out(tool: PredictiveAnalyticsTool, db_session: Session):
    asset = make_asset(
        support_end_date=REFERENCE_DATE + timedelta(days=3650),
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=10,
    )
    seed(db_session, asset)

    result = tool.forecast(
        db_session, asset.id, reference_date=REFERENCE_DATE, assumed_annual_growth_percent=0.1
    )

    assert result["replacement_risk_forecast"]["forecast"]["risk_level"] == "low"


# --- CrewAI invocation entrypoint ---------------------------------------------


def test_real_crewai_run_invocation_path_works(tool: PredictiveAnalyticsTool, db_session: Session):
    asset = make_asset(capacity_total=100, capacity_usable=100, capacity_utilized=50)
    seed(db_session, asset)

    result = tool.run(asset_id=str(asset.id), reference_date=REFERENCE_DATE.isoformat())

    assert result["found"] is True
    assert "disclaimer" in result


def test_input_schema_requires_asset_id(tool: PredictiveAnalyticsTool):
    from app.tools.predictive_analytics_tool import PredictiveAnalyticsToolInput

    with pytest.raises(Exception):
        PredictiveAnalyticsToolInput.model_validate({})
