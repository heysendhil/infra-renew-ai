"""Pydantic API schemas for POST /recommendations/{recommendation_id}/approve
and .../reject (Task 18.1, Task 23.4).

"Approval endpoints record human action but do not execute real
commercial transactions" (master file, Task 18.1) - enforced here as a
literal, unbypassable field (`real_transaction_executed: Literal[False]`),
the same hard-invariant pattern Phases 14/15/17 already established
for `human_approval_required`/the DRAFT marker.

Task 23.4: "Approval requires authenticated human action." `actor` is
now a REQUIRED, non-empty field (Phase 18 had it optional) - the named
human behind the decision must always be recorded. `actor` itself
remains a self-declared identity (there is no per-user login/session
system in V1 to authenticate it against - a real, disclosed limitation,
distinct from the real, verified `Authorization: Bearer <token>`
credential this endpoint separately requires just to reach this
handler at all - see app/security/authorization.py's module
docstring), not full per-user authentication, and is not claimed to be.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ApprovalAction = Literal["approved", "rejected"]


class ApprovalActionRequest(BaseModel):
    actor: str = Field(min_length=1, description="The named human making this decision - required, never blank.")
    comment: str | None = None


class ApprovalActionResponse(BaseModel):
    recommendation_id: UUID
    action: ApprovalAction
    actor: str
    comment: str | None
    recorded_at: datetime
    human_approval_required: Literal[True] = True
    real_transaction_executed: Literal[False] = False
