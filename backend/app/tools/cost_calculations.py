"""Cost calculations (Task 13.1) - pure, deterministic math.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 13, Task 13.1: "Implement
deterministic: annual_cost, multi_year_cost, capacity_expansion_cost,
migration_cost, support_cost."

Same design pattern as Phase 9's `capacity_calculations.py`
(`calculate_growth_rate`/`forecast_capacity`): no per-unit expansion
price, replacement asset cost, or migration cost exists anywhere in
the schema (there is no such table/field), so these are implemented
as genuine, fully-working pure math functions that require the
caller to supply the relevant figures. This satisfies "Implement ..."
literally, without inventing a pricing dataset the master file does
not ask this phase to build. `cost_optimization_tool.py`'s
`compare_options()` is the layer that decides, per option, whether
real data exists to call these functions or whether the assumption is
missing - never silently substituting a guessed number for a missing
one.
"""


def annual_cost(recurring_cost: float, billing_periods_per_year: int = 1) -> float:
    """Annualize a recurring cost. `billing_periods_per_year=1` means the cost is already annual."""
    if recurring_cost < 0:
        raise ValueError("recurring_cost must not be negative")
    if billing_periods_per_year <= 0:
        raise ValueError("billing_periods_per_year must be positive")
    return recurring_cost * billing_periods_per_year


def multi_year_cost(annual_cost_value: float, years: int, annual_increase_rate: float = 0.0) -> float:
    """Total cost over `years`, optionally compounding at `annual_increase_rate` per year.

    Design decision: compounding (not flat), since annual support/
    maintenance costs realistically increase year over year; a rate
    of 0.0 (the default) reduces to a flat `annual_cost_value * years`.
    """
    if annual_cost_value < 0:
        raise ValueError("annual_cost_value must not be negative")
    if years <= 0:
        raise ValueError("years must be positive")
    if annual_increase_rate < 0:
        raise ValueError("annual_increase_rate must not be negative")
    return sum(annual_cost_value * ((1 + annual_increase_rate) ** i) for i in range(years))


def capacity_expansion_cost(additional_capacity_units: float, cost_per_unit: float) -> float:
    """Cost of adding `additional_capacity_units` at `cost_per_unit` (both caller-supplied)."""
    if additional_capacity_units < 0:
        raise ValueError("additional_capacity_units must not be negative")
    if cost_per_unit < 0:
        raise ValueError("cost_per_unit must not be negative")
    return additional_capacity_units * cost_per_unit


def migration_cost(
    one_time_migration_cost: float,
    new_annual_cost: float,
    years: int,
    annual_increase_rate: float = 0.0,
) -> float:
    """One-time migration cost plus the new platform's multi-year running cost."""
    if one_time_migration_cost < 0:
        raise ValueError("one_time_migration_cost must not be negative")
    return one_time_migration_cost + multi_year_cost(new_annual_cost, years, annual_increase_rate)


def support_cost(asset_value: float, support_cost_percent: float) -> float:
    """Estimated annual support cost as a percentage of asset value.

    Used only where no real `annual_support_cost` figure exists (e.g.
    a not-yet-purchased replacement asset) - both inputs must be
    explicitly supplied by the caller, never invented.
    """
    if asset_value < 0:
        raise ValueError("asset_value must not be negative")
    if support_cost_percent < 0:
        raise ValueError("support_cost_percent must not be negative")
    return asset_value * (support_cost_percent / 100)
