"""Recommendation approval API (Task 18.1).

POST /recommendations/{recommendation_id}/approve
POST /recommendations/{recommendation_id}/reject

"Approval endpoints record human action but do not execute real
commercial transactions" (master file, Task 18.1). No dedicated
Recommendation ORM entity exists (docs/data-architecture.md documents
this as a later, unimplemented task) - a recommendation is identified
by the `job_id` of the completed investigation that produced it
(`InfraRenewFlow`'s `recommendation` field), so this endpoint never
invents a separate Recommendation identity space. Recording an
approval/rejection here is exactly that - a record of human action,
via `ApprovalStore` (Phase 18) - never a renewal execution, purchase,
or vendor communication being sent.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_approval_store, get_job_store
from app.schemas.recommendation import ApprovalActionRequest, ApprovalActionResponse
from app.security.authorization import Role, require_approver
from app.services.investigation_store import ApprovalStore, InvestigationJobStore

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


def _resolve_recommendation_job(recommendation_id: uuid.UUID, job_store: InvestigationJobStore):
    job = job_store.get(recommendation_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    if job.status != "completed" or not job.result or job.result.get("recommendation") is None:
        raise HTTPException(status_code=409, detail="Recommendation is not available for this investigation")
    return job


@router.post("/{recommendation_id}/approve", response_model=ApprovalActionResponse)
def approve_recommendation(
    recommendation_id: uuid.UUID,
    request: ApprovalActionRequest,
    job_store: InvestigationJobStore = Depends(get_job_store),
    approval_store: ApprovalStore = Depends(get_approval_store),
    role: Role = Depends(require_approver),
) -> ApprovalActionResponse:
    _resolve_recommendation_job(recommendation_id, job_store)

    existing = approval_store.get(recommendation_id)
    if existing is not None:
        raise HTTPException(status_code=409, detail=f"Recommendation already {existing.action}")

    record = approval_store.record(
        recommendation_id, "approved", actor=request.actor, comment=request.comment
    )
    return ApprovalActionResponse(
        recommendation_id=record.recommendation_id,
        action=record.action,
        actor=record.actor,
        comment=record.comment,
        recorded_at=record.recorded_at,
    )


@router.post("/{recommendation_id}/reject", response_model=ApprovalActionResponse)
def reject_recommendation(
    recommendation_id: uuid.UUID,
    request: ApprovalActionRequest,
    job_store: InvestigationJobStore = Depends(get_job_store),
    approval_store: ApprovalStore = Depends(get_approval_store),
    role: Role = Depends(require_approver),
) -> ApprovalActionResponse:
    _resolve_recommendation_job(recommendation_id, job_store)

    existing = approval_store.get(recommendation_id)
    if existing is not None:
        raise HTTPException(status_code=409, detail=f"Recommendation already {existing.action}")

    record = approval_store.record(
        recommendation_id, "rejected", actor=request.actor, comment=request.comment
    )
    return ApprovalActionResponse(
        recommendation_id=record.recommendation_id,
        action=record.action,
        actor=record.actor,
        comment=record.comment,
        recorded_at=record.recorded_at,
    )
