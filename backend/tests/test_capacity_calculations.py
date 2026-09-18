"""Tests for capacity calculations (Task 9.1) - pure functions, no DB."""

import pytest

from app.tools.capacity_calculations import calculate_growth_rate, forecast_capacity, utilization_percent

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]



def test_utilization_percent_normal():
    assert utilization_percent(50, 100) == 50.0


def test_utilization_percent_missing_used_returns_none():
    assert utilization_percent(None, 100) is None


def test_utilization_percent_missing_usable_returns_none():
    assert utilization_percent(50, None) is None


def test_utilization_percent_zero_usable_returns_none_not_divide_by_zero():
    assert utilization_percent(50, 0) is None


def test_calculate_growth_rate_positive_growth():
    assert calculate_growth_rate(100, 150) == 0.5


def test_calculate_growth_rate_negative_growth():
    assert calculate_growth_rate(100, 80) == -0.2


def test_calculate_growth_rate_rapid_growth():
    assert calculate_growth_rate(100, 180) == pytest.approx(0.8)


def test_calculate_growth_rate_over_multiple_periods():
    assert calculate_growth_rate(100, 150, periods=5) == 0.1


def test_calculate_growth_rate_zero_previous_raises():
    with pytest.raises(ValueError):
        calculate_growth_rate(0, 100)


def test_calculate_growth_rate_invalid_periods_raises():
    with pytest.raises(ValueError):
        calculate_growth_rate(100, 150, periods=0)


def test_forecast_capacity_grows():
    assert forecast_capacity(100, 0.1, 3) == pytest.approx(130.0)


def test_forecast_capacity_zero_periods_ahead_returns_current():
    assert forecast_capacity(100, 0.5, 0) == 100.0


def test_forecast_capacity_negative_periods_raises():
    with pytest.raises(ValueError):
        forecast_capacity(100, 0.1, -1)


def test_calculations_are_deterministic():
    assert calculate_growth_rate(100, 150) == calculate_growth_rate(100, 150)
    assert forecast_capacity(100, 0.1, 3) == forecast_capacity(100, 0.1, 3)
