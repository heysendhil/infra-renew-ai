"""Tests for cost_calculations.py (Task 13.1) - pure, deterministic math."""

import pytest

from app.tools.cost_calculations import (
    annual_cost,
    capacity_expansion_cost,
    migration_cost,
    multi_year_cost,
    support_cost,
)

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]



def test_annual_cost_identity_at_default_billing_periods():
    assert annual_cost(1000) == 1000


def test_annual_cost_multiplies_by_billing_periods():
    assert annual_cost(250, billing_periods_per_year=4) == 1000


def test_annual_cost_rejects_negative_recurring_cost():
    with pytest.raises(ValueError):
        annual_cost(-1)


def test_annual_cost_rejects_non_positive_billing_periods():
    with pytest.raises(ValueError):
        annual_cost(100, billing_periods_per_year=0)


def test_multi_year_cost_flat_with_zero_increase_rate():
    assert multi_year_cost(1000, years=3) == 3000


def test_multi_year_cost_compounds_with_increase_rate():
    # Year 1: 1000, Year 2: 1050, Year 3: 1102.5
    result = multi_year_cost(1000, years=3, annual_increase_rate=0.05)
    assert result == pytest.approx(3152.5)


def test_multi_year_cost_rejects_non_positive_years():
    with pytest.raises(ValueError):
        multi_year_cost(1000, years=0)


def test_multi_year_cost_rejects_negative_annual_cost():
    with pytest.raises(ValueError):
        multi_year_cost(-1, years=1)


def test_capacity_expansion_cost_multiplies_units_by_price():
    assert capacity_expansion_cost(10, 500) == 5000


def test_capacity_expansion_cost_rejects_negative_inputs():
    with pytest.raises(ValueError):
        capacity_expansion_cost(-1, 500)
    with pytest.raises(ValueError):
        capacity_expansion_cost(10, -1)


def test_migration_cost_adds_one_time_and_multi_year_running_cost():
    result = migration_cost(one_time_migration_cost=15000, new_annual_cost=8000, years=3)
    assert result == 15000 + 24000


def test_migration_cost_supports_annual_increase_rate():
    result = migration_cost(one_time_migration_cost=1000, new_annual_cost=1000, years=2, annual_increase_rate=0.1)
    assert result == pytest.approx(1000 + 1000 + 1100)


def test_migration_cost_rejects_negative_one_time_cost():
    with pytest.raises(ValueError):
        migration_cost(one_time_migration_cost=-1, new_annual_cost=1000, years=1)


def test_support_cost_percentage_of_asset_value():
    assert support_cost(60000, 18) == pytest.approx(10800)


def test_support_cost_rejects_negative_inputs():
    with pytest.raises(ValueError):
        support_cost(-1, 18)
    with pytest.raises(ValueError):
        support_cost(1000, -1)
