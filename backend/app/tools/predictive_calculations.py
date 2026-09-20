"""Predictive calculations (Phase 29) — pure, deterministic math.

Per `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` Phase 29 ("Predictive Renewal
Intelligence"): "Implement forecasting for: Capacity, Lifecycle,
Renewal timing, Cost, Replacement risk. Clearly distinguish: Historical
fact, Forecast, Assumption, AI-generated recommendation. Never present
forecasts as guaranteed outcomes."

No forecast in this module is ever computed from fabricated history.
This project's real schema has no historical time-series table for
capacity (`app/tools/capacity_calculations.py`'s own module docstring,
Phase 9) - every growth/escalation rate used here is an explicit,
caller-supplied **assumption**, never inferred from a single data
point. This is the same "Assumption," clearly labeled, Task 13's
`CostOptimizationTool` already uses for its own expansion/replacement
scenarios (`expansion_additional_capacity`, `replacement_purchase_cost`,
...) - Phase 29 applies the identical, already-established pattern to
five new dimensions, never inventing a new methodology.

`REPLACEMENT_RISK_HIGH_WINDOW_DAYS`/`REPLACEMENT_RISK_MEDIUM_WINDOW_DAYS`
and `REPLACEMENT_RISK_HIGH_YEARS`/`REPLACEMENT_RISK_MEDIUM_YEARS` are
design decisions, not master-file requirements - explicit, named
thresholds (exactly like `HIGH_UTILIZATION_THRESHOLD_PERCENT`,
Phase 12) rather than an invented, unexplainable score.
"""

from __future__ import annotations

REPLACEMENT_RISK_HIGH_WINDOW_DAYS = 365
REPLACEMENT_RISK_MEDIUM_WINDOW_DAYS = 3 * 365
REPLACEMENT_RISK_HIGH_YEARS = 1.0
REPLACEMENT_RISK_MEDIUM_YEARS = 3.0

FORECAST_DISCLAIMER = "Forecasts are estimates based on stated assumptions - never guaranteed outcomes."


def years_until_utilization_threshold(
    current_utilization_percent: float, assumed_annual_growth_percent: float, threshold_percent: float
) -> float | None:
    """Linear projection (Phase 9's own `forecast_capacity()` model,
    `current * (1 + rate * periods)`, expressed in percentage-point
    terms here) of how many years until utilization reaches
    `threshold_percent`, given an explicit, caller-supplied assumed
    annual growth rate in percentage points per year.

    Returns `None` (never a fabricated number) when the threshold is
    already crossed (0.0, reported explicitly by the caller instead),
    or when the assumed growth is zero/negative and the threshold has
    not yet been reached - utilization will never cross it under that
    assumption, which is itself real information, not "no answer.\""""
    if current_utilization_percent >= threshold_percent:
        return 0.0
    if assumed_annual_growth_percent <= 0:
        return None
    return (threshold_percent - current_utilization_percent) / assumed_annual_growth_percent


def classify_replacement_risk(
    *, days_until_support_end: int | None, is_past_support_end: bool, years_until_high_utilization: float | None
) -> tuple[str | None, list[str], list[str]]:
    """A deterministic, rule-based (never ML, never LLM) classification
    into "high"/"medium"/"low", or `None` when no contributing
    evidence exists at all. Returns `(risk_level, contributing_factors,
    missing_evidence_factors)` so the caller can show its work, never
    a bare, unexplained label."""
    contributing: list[str] = []
    missing: list[str] = []

    lifecycle_evidence = days_until_support_end is not None or is_past_support_end
    if lifecycle_evidence:
        contributing.append("lifecycle_forecast")
    else:
        missing.append("lifecycle_forecast")

    capacity_evidence = years_until_high_utilization is not None
    if capacity_evidence:
        contributing.append("capacity_forecast")
    else:
        missing.append("capacity_forecast")

    if not lifecycle_evidence and not capacity_evidence:
        return None, contributing, missing

    is_high = is_past_support_end or (
        days_until_support_end is not None and days_until_support_end <= REPLACEMENT_RISK_HIGH_WINDOW_DAYS
    ) or (
        years_until_high_utilization is not None and years_until_high_utilization <= REPLACEMENT_RISK_HIGH_YEARS
    )
    if is_high:
        return "high", contributing, missing

    is_medium = (
        days_until_support_end is not None and days_until_support_end <= REPLACEMENT_RISK_MEDIUM_WINDOW_DAYS
    ) or (
        years_until_high_utilization is not None and years_until_high_utilization <= REPLACEMENT_RISK_MEDIUM_YEARS
    )
    if is_medium:
        return "medium", contributing, missing

    return "low", contributing, missing
