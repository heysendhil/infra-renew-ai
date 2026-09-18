"""Pydantic API schemas for POST /recommendations/{recommendation_id}/approve
and .../reject (Task 18.1).

"Approval endpoints record human action but do not execute real
commercial transactions" (master file, Task 18.1) - enforced here as a
literal, unbypassable field (`real_transaction_executed: Literal[False]`),
the same hard-invariant pattern Phases 14/15/17 already established
for `human_approval_required`/the DRAFT marker.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

ApprovalAction = Literal["approved", "rejected"]


class ApprovalActionRequest(BaseModel):
    actor: str | None = None
    comment: str | None = None


class ApprovalActionResponse(BaseModel):
    recommendation_id: UUID
    action: ApprovalAction
    actor: str | None
    comment: str | None
    recorded_at: datetime
    human_approval_required: Literal[True] = True
    real_transaction_executed: Literal[False] = False
