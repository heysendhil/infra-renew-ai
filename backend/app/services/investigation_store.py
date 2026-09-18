"""In-process job/approval stores backing Task 18.1's investigation and
recommendation-approval endpoints.

Design decision: no master task phase ever specified an Investigation/
Job/Recommendation-approval ORM table (Phase 2.4+'s "Recommendation"
was never implemented as an entity, per docs/data-architecture.md).
Rather than invent a new persisted data model the master file does not
require, these are process-local, in-memory stores - genuinely
functional for a single running process (this is what
`GET /investigations/{job_id}` and the approve/reject endpoints
actually read from), explicitly documented as not surviving a process
restart or scaling across multiple workers. Both are ordinary Python
classes (not FastAPI-specific), used via constructor injection so each
test gets its own isolated store instance rather than sharing mutable
module-level state.
"""

import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal

InvestigationStatus = Literal["pending", "running", "completed", "failed"]
ApprovalAction = Literal["approved", "rejected"]


@dataclass
class InvestigationJob:
    job_id: uuid.UUID
    asset_id: uuid.UUID
    status: InvestigationStatus
    created_at: datetime
    completed_at: datetime | None = None
    result: dict[str, Any] | None = None
    error: str | None = None


@dataclass
class ApprovalRecord:
    recommendation_id: uuid.UUID
    action: ApprovalAction
    actor: str | None
    comment: str | None
    recorded_at: datetime


class InvestigationJobStore:
    """Thread-safe, process-local store of investigation jobs."""

    def __init__(self) -> None:
        self._jobs: dict[uuid.UUID, InvestigationJob] = {}
        self._lock = threading.Lock()

    def create(self, asset_id: uuid.UUID) -> InvestigationJob:
        job = InvestigationJob(
            job_id=uuid.uuid4(), asset_id=asset_id, status="pending", created_at=datetime.now(UTC)
        )
        with self._lock:
            self._jobs[job.job_id] = job
        return job

    def get(self, job_id: uuid.UUID) -> InvestigationJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_by_asset(self, asset_id: uuid.UUID) -> list[InvestigationJob]:
        """Most-recent-first, per `created_at` - used by Phase 19's Asset
        Detail / Investigation pages to find an asset's past investigations
        without requiring the caller to already know a job_id."""
        with self._lock:
            matches = [job for job in self._jobs.values() if job.asset_id == asset_id]
        return sorted(matches, key=lambda job: job.created_at, reverse=True)

    def mark_running(self, job_id: uuid.UUID) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is not None:
                job.status = "running"

    def mark_completed(self, job_id: uuid.UUID, result: dict[str, Any]) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is not None:
                job.status = "completed"
                job.result = result
                job.completed_at = datetime.now(UTC)

    def mark_failed(self, job_id: uuid.UUID, error: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is not None:
                job.status = "failed"
                job.error = error
                job.completed_at = datetime.now(UTC)


class ApprovalStore:
    """Thread-safe, process-local store of recommendation approve/reject actions.

    Records human action only - never executes a real commercial
    transaction (master file, Task 18.1).
    """

    def __init__(self) -> None:
        self._records: dict[uuid.UUID, ApprovalRecord] = {}
        self._lock = threading.Lock()

    def get(self, recommendation_id: uuid.UUID) -> ApprovalRecord | None:
        with self._lock:
            return self._records.get(recommendation_id)

    def record(
        self,
        recommendation_id: uuid.UUID,
        action: ApprovalAction,
        *,
        actor: str | None = None,
        comment: str | None = None,
    ) -> ApprovalRecord:
        record = ApprovalRecord(
            recommendation_id=recommendation_id,
            action=action,
            actor=actor,
            comment=comment,
            recorded_at=datetime.now(UTC),
        )
        with self._lock:
            self._records[recommendation_id] = record
        return record


default_job_store = InvestigationJobStore()
default_approval_store = ApprovalStore()
