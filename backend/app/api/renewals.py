"""Renewal API (Task 18.1).

GET /renewals/upcoming        - read-only
POST /renewals/investigate    - starts an investigation (background job)
GET /investigations/{job_id}  - polls an investigation's status/result

`POST /renewals/investigate` is FastAPI's boundary onto `InfraRenewFlow`
(Phase 17) - per docs/architecture.md, "FastAPI validates the request,
invokes CrewAI Flow" and "CrewAI Flow is invoked only by FastAPI,
never directly by the frontend." No direct DB/Flow access is exposed
to the frontend beyond this HTTP boundary.
"""

import uuid
from collections.abc import Callable
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_job_store, get_rag_tool, get_session_factory
from app.db.models.contract import Contract
from app.db.session import get_db
from app.flow.infra_renew_flow import InfraRenewFlow
from app.schemas.investigation import InvestigationAccepted, InvestigationRequest, InvestigationStatusResponse
from app.schemas.renewal_upcoming import UpcomingRenewalRead
from app.security.authorization import Role, require_engineer_or_above
from app.services.investigation_store import InvestigationJobStore
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_calculations import DEFAULT_RISK_WINDOW_BOUNDARIES
from app.tools.renewal_calculations import days_to_expiry as _days_to_expiry
from app.tools.renewal_calculations import renewal_window as _renewal_window

router = APIRouter(tags=["renewals"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 200
DEFAULT_WITHIN_DAYS = DEFAULT_RISK_WINDOW_BOUNDARIES[-1]  # matches the ">120 days" boundary


@router.get("/renewals/upcoming", response_model=list[UpcomingRenewalRead])
def list_upcoming_renewals(
    within_days: int = Query(DEFAULT_WITHIN_DAYS, ge=0),
    reference_date: date | None = Query(default=None),
    limit: int = Query(DEFAULT_LIMIT, gt=0, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[UpcomingRenewalRead]:
    as_of = reference_date or date.today()
    contracts = (
        db.query(Contract)
        .filter(Contract.end_date.is_not(None))
        .order_by(Contract.end_date, Contract.id)
        .all()
    )

    upcoming: list[UpcomingRenewalRead] = []
    for contract in contracts:
        remaining = _days_to_expiry(contract.end_date, as_of)
        if remaining < 0 or remaining > within_days:
            continue
        upcoming.append(
            UpcomingRenewalRead(
                contract_id=contract.id,
                asset_id=contract.asset_id,
                vendor_name=contract.vendor_name,
                end_date=contract.end_date,
                days_to_expiry=remaining,
                renewal_window=_renewal_window(remaining),
            )
        )
    return upcoming[offset : offset + limit]


def _run_investigation(
    job_id: uuid.UUID,
    request: InvestigationRequest,
    session_factory: Callable[[], Session],
    rag_tool: RAGTool,
    job_store: InvestigationJobStore,
) -> None:
    job_store.mark_running(job_id)
    try:
        flow = InfraRenewFlow(session_factory=session_factory, rag_tool=rag_tool)
        result = flow.kickoff(
            inputs={
                "investigation_id": str(job_id),
                "asset_id": str(request.asset_id),
                "years": request.years,
                "replacement_purchase_cost": request.replacement_purchase_cost,
                "replacement_support_cost_percent": request.replacement_support_cost_percent,
                "expansion_additional_capacity": request.expansion_additional_capacity,
                "expansion_cost_per_unit": request.expansion_cost_per_unit,
                "migration_one_time_cost": request.migration_one_time_cost,
                "migration_new_annual_cost": request.migration_new_annual_cost,
            }
        )
        job_store.mark_completed(job_id, result)
    except Exception as exc:  # the Flow itself already catches Crew/LLM failures;
        # this is a last-resort guard against a genuinely unexpected error.
        job_store.mark_failed(job_id, str(exc))


@router.post("/renewals/investigate", response_model=InvestigationAccepted, status_code=status.HTTP_202_ACCEPTED)
def start_investigation(
    request: InvestigationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    session_factory: Callable[[], Session] = Depends(get_session_factory),
    rag_tool: RAGTool = Depends(get_rag_tool),
    job_store: InvestigationJobStore = Depends(get_job_store),
    role: Role = Depends(require_engineer_or_above),
) -> InvestigationAccepted:
    asset_tool = AssetInventoryTool(session_factory=lambda: db)
    if asset_tool.get_asset_details(db, request.asset_id) is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    job = job_store.create(request.asset_id)
    background_tasks.add_task(_run_investigation, job.job_id, request, session_factory, rag_tool, job_store)
    return InvestigationAccepted(job_id=job.job_id, status=job.status)


@router.get("/investigations", response_model=list[InvestigationStatusResponse])
def list_investigations(
    asset_id: uuid.UUID = Query(...),
    job_store: InvestigationJobStore = Depends(get_job_store),
) -> list[InvestigationStatusResponse]:
    # Not one of Task 18.1's originally-named 8 endpoints - added in
    # Phase 19 as a documented, required-now dependency so the Asset
    # Detail/Investigation pages can find an asset's past
    # investigations without already knowing a job_id.
    return [
        InvestigationStatusResponse(
            job_id=job.job_id,
            status=job.status,
            asset_id=job.asset_id,
            created_at=job.created_at,
            completed_at=job.completed_at,
            result=job.result,
            error=job.error,
        )
        for job in job_store.list_by_asset(asset_id)
    ]


@router.get("/investigations/{job_id}", response_model=InvestigationStatusResponse)
def get_investigation(
    job_id: uuid.UUID,
    job_store: InvestigationJobStore = Depends(get_job_store),
) -> InvestigationStatusResponse:
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return InvestigationStatusResponse(
        job_id=job.job_id,
        status=job.status,
        asset_id=job.asset_id,
        created_at=job.created_at,
        completed_at=job.completed_at,
        result=job.result,
        error=job.error,
    )
