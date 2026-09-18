"""Pydantic API response schema for GET /dashboard/summary (Phase 19, Task 19.1).

Not part of Task 18.1's originally-named 8 endpoints - a documented,
required-now dependency (see docs/phases/phase-19-nextjs-dashboard/
understanding.md): Task 19.1 requires 6 dashboard aggregate metrics
that no Phase 18 endpoint provides. Every field here is computed from
real, already-tested deterministic sources (Asset/Contract counts,
renewal_calculations, real recurring_cost figures) - never fabricated.
"""

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_assets: int
    upcoming_renewals_count: int
    renewals_within_30_days: int
    renewals_within_90_days: int

    # "High Risk" requires the Risk Analyst Agent's overall_risk_level
    # judgment (Phase 12), which is deliberately an LLM-only synthesis
    # - never a hard-coded formula (see Phase 12's understanding.md).
    # No live LLM API key exists in this environment, so this is
    # honestly reported unavailable rather than a fabricated count or
    # an invented classification rule.
    high_risk_count: int | None
    high_risk_evidence_available: bool

    # Annualized recurring_cost, summed per currency, across contracts
    # within the same upcoming-renewal window - grouped by currency
    # rather than blended into one figure, since no exchange-rate data
    # exists anywhere in this schema (the same documented gap as
    # Phase 13's CostOptimizationTool).
    estimated_renewal_spend: dict[str, float]
    estimated_renewal_spend_evidence_available: bool
