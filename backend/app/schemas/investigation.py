"""Pydantic API schemas for POST /renewals/investigate and
GET /investigations/{job_id} (Task 18.1).
"""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

InvestigationStatus = Literal["pending", "running", "completed", "failed"]


class InvestigationRequest(BaseModel):
    asset_id: UUID
    years: int = Field(default=3, gt=0)
    replacement_purchase_cost: float | None = None
    replacement_support_cost_percent: float | None = None
    expansion_additional_capacity: float | None = None
    expansion_cost_per_unit: float | None = None
    migration_one_time_cost: float | None = None
    migration_new_annual_cost: float | None = None


class InvestigationAccepted(BaseModel):
    job_id: UUID
    status: InvestigationStatus


class InvestigationStatusResponse(BaseModel):
    job_id: UUID
    status: InvestigationStatus
    asset_id: UUID
    created_at: datetime
    completed_at: datetime | None
    result: dict[str, Any] | None
    error: str | None
