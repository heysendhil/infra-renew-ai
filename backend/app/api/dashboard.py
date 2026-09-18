"""Dashboard summary API (Phase 19, Task 19.1) - read-only.

GET /dashboard/summary

Not one of Task 18.1's originally-named 8 endpoints - added in Phase
19 as a documented, required-now dependency (see
docs/phases/phase-19-nextjs-dashboard/understanding.md): Task 19.1
requires 6 aggregate metrics no Phase 18 endpoint provides. Composes
only already-tested, deterministic sources (Asset/Contract queries,
renewal_calculations, Phase 8) - never a live LLM, never fabricated
data.
"""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.models.asset import Asset
from app.db.models.contract import Contract
from app.db.session import get_db
from app.schemas.dashboard import DashboardSummary
from app.tools.renewal_calculations import DEFAULT_RISK_WINDOW_BOUNDARIES
from app.tools.renewal_calculations import days_to_expiry as _days_to_expiry

router = APIRouter(tags=["dashboard"])

WITHIN_30_DAYS = DEFAULT_RISK_WINDOW_BOUNDARIES[0]
WITHIN_90_DAYS = 90
DEFAULT_WITHIN_DAYS = DEFAULT_RISK_WINDOW_BOUNDARIES[-1]


@router.get("/dashboard/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    reference_date: date | None = Query(default=None),
    within_days: int = Query(DEFAULT_WITHIN_DAYS, ge=0),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    as_of = reference_date or date.today()

    total_assets = db.query(Asset).count()

    contracts_with_end_date = db.query(Contract).filter(Contract.end_date.is_not(None)).all()

    upcoming = 0
    within_30 = 0
    within_90 = 0
    spend_by_currency: dict[str, float] = {}
    any_upcoming_has_cost_evidence = False

    for contract in contracts_with_end_date:
        remaining = _days_to_expiry(contract.end_date, as_of)
        if remaining < 0:
            continue
        if remaining <= within_days:
            upcoming += 1
            if contract.recurring_cost is not None:
                any_upcoming_has_cost_evidence = True
                currency = contract.currency or "UNKNOWN"
                spend_by_currency[currency] = spend_by_currency.get(currency, 0.0) + float(contract.recurring_cost)
        if remaining <= WITHIN_30_DAYS:
            within_30 += 1
        if remaining <= WITHIN_90_DAYS:
            within_90 += 1

    return DashboardSummary(
        total_assets=total_assets,
        upcoming_renewals_count=upcoming,
        renewals_within_30_days=within_30,
        renewals_within_90_days=within_90,
        high_risk_count=None,
        high_risk_evidence_available=False,
        estimated_renewal_spend=spend_by_currency,
        estimated_renewal_spend_evidence_available=any_upcoming_has_cost_evidence,
    )
