"""Tests for predictive calculations (Phase 29) - pure functions, no DB."""

import pytest

from app.tools.predictive_calculations import (
    REPLACEMENT_RISK_HIGH_WINDOW_DAYS,
    REPLACEMENT_RISK_HIGH_YEARS,
    REPLACEMENT_RISK_MEDIUM_WINDOW_DAYS,
    REPLACEMENT_RISK_MEDIUM_YEARS,
    classify_replacement_risk,
    years_until_utilization_threshold,
)

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]


# --- years_until_utilization_threshold --------------------------------------


def test_years_until_threshold_already_crossed_returns_zero():
    assert years_until_utilization_threshold(90.0, 5.0, 85.0) == 0.0


def test_years_until_threshold_normal_linear_projection():
    # (85 - 50) / 5 = 7 years, matching capacity_calculations.forecast_capacity's
    # own linear model, expressed the other way around (solve for time, not value).
    assert years_until_utilization_threshold(50.0, 5.0, 85.0) == 7.0


def test_years_until_threshold_zero_growth_never_reaches_it():
    assert years_until_utilization_threshold(50.0, 0.0, 85.0) is None


def test_years_until_threshold_negative_growth_never_reaches_it():
    assert years_until_utilization_threshold(50.0, -2.0, 85.0) is None


# --- classify_replacement_risk ----------------------------------------------


def test_classify_replacement_risk_no_evidence_returns_none():
    risk_level, contributing, missing = classify_replacement_risk(
        days_until_support_end=None, is_past_support_end=False, years_until_high_utilization=None
    )
    assert risk_level is None
    assert contributing == []
    assert missing == ["lifecycle_forecast", "capacity_forecast"]


def test_classify_replacement_risk_past_support_end_is_high():
    risk_level, contributing, _ = classify_replacement_risk(
        days_until_support_end=-10, is_past_support_end=True, years_until_high_utilization=None
    )
    assert risk_level == "high"
    assert "lifecycle_forecast" in contributing


def test_classify_replacement_risk_support_end_within_high_window_is_high():
    risk_level, _, _ = classify_replacement_risk(
        days_until_support_end=REPLACEMENT_RISK_HIGH_WINDOW_DAYS - 1,
        is_past_support_end=False,
        years_until_high_utilization=None,
    )
    assert risk_level == "high"


def test_classify_replacement_risk_capacity_within_high_years_is_high():
    risk_level, _, _ = classify_replacement_risk(
        days_until_support_end=None, is_past_support_end=False, years_until_high_utilization=REPLACEMENT_RISK_HIGH_YEARS
    )
    assert risk_level == "high"


def test_classify_replacement_risk_support_end_within_medium_window_is_medium():
    risk_level, _, _ = classify_replacement_risk(
        days_until_support_end=REPLACEMENT_RISK_MEDIUM_WINDOW_DAYS - 1,
        is_past_support_end=False,
        years_until_high_utilization=None,
    )
    assert risk_level == "medium"


def test_classify_replacement_risk_capacity_within_medium_years_is_medium():
    risk_level, _, _ = classify_replacement_risk(
        days_until_support_end=None,
        is_past_support_end=False,
        years_until_high_utilization=REPLACEMENT_RISK_MEDIUM_YEARS,
    )
    assert risk_level == "medium"


def test_classify_replacement_risk_far_out_evidence_is_low():
    risk_level, contributing, missing = classify_replacement_risk(
        days_until_support_end=REPLACEMENT_RISK_MEDIUM_WINDOW_DAYS + 1,
        is_past_support_end=False,
        years_until_high_utilization=REPLACEMENT_RISK_MEDIUM_YEARS + 1,
    )
    assert risk_level == "low"
    assert contributing == ["lifecycle_forecast", "capacity_forecast"]
    assert missing == []
