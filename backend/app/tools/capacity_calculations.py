"""Capacity calculations (Task 9.1) - pure, deterministic math.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 9, Task 9.1:
    "Implement: get_current_capacity(), get_utilization(),
    get_historical_growth(), calculate_growth_rate(),
    forecast_capacity(). Deterministic calculations should not
    require an LLM."

IMPORTANT - a real, deliberately-handled dependency gap:

Phase 3's master-file Task 3.3 ("Capacity metrics" - a historical
time-series table: asset_id, measurement_date, capacity_tb, used_tb,
utilization_percent, growth_tb) was never implemented in this
repository (documented in docs/phases/phase-03-synthetic-data/ as a
known gap). The `Asset` ORM model only has point-in-time capacity
fields (capacity_total/capacity_usable/capacity_utilized) - there is
no historical series anywhere in the schema.

Per this session's explicit Phase 9 instructions: "Do not invent a
historical capacity metrics model if the master task does not require
implementing one at this phase... Do not silently change the
architecture." No historical table is added here. Instead:

- `utilization_percent()` works fully - it only needs the Asset's
  existing point-in-time fields.
- `calculate_growth_rate()` and `forecast_capacity()` are implemented
  as genuine, fully-working pure math functions - they just require
  the caller to supply the data points (there is nothing in the
  schema to look them up from automatically). This satisfies "Implement
  ... calculate_growth_rate(), forecast_capacity()" literally.
- `capacity_tool.py`'s `get_historical_growth()` - the *tool-level*,
  asset-ID-based lookup - honestly reports "no historical data
  available" for every asset, because that is the truth of the
  current schema, never a fabricated trend. This directly matches
  Task 9.3's own explicit "no history" test case.
"""


def utilization_percent(used: float | None, usable: float | None) -> float | None:
    """Utilization as a percentage of usable capacity. None if data is missing or usable is 0."""
    if used is None or usable is None or usable == 0:
        return None
    return round((used / usable) * 100, 2)


def calculate_growth_rate(previous_value: float, current_value: float, periods: float = 1) -> float:
    """Per-period growth rate as a fraction (e.g. 0.25 = 25% growth per period).

    Design decision: simple (linear) rate over the given number of
    periods - `(current - previous) / previous / periods` - not a
    compounding/exponential model, since the master file specifies no
    particular growth model and a simple rate is the more conservative,
    more easily-verified choice.
    """
    if previous_value == 0:
        raise ValueError("cannot calculate a growth rate from a previous_value of 0")
    if periods <= 0:
        raise ValueError("periods must be positive")
    return (current_value - previous_value) / previous_value / periods


def forecast_capacity(current_value: float, growth_rate_per_period: float, periods_ahead: float) -> float:
    """Simple linear forecast: current_value * (1 + growth_rate_per_period * periods_ahead).

    Design decision: linear, not compounding - documented here since
    the master file specifies no particular forecasting model.
    """
    if periods_ahead < 0:
        raise ValueError("periods_ahead must not be negative")
    return current_value * (1 + growth_rate_per_period * periods_ahead)
