"""RenewalMonitoringTool - deterministic CrewAI tool wrapping Task 8.1's
calculations with real Contract data (Task 8.2's Agent needs a Tool,
per the established Agent/Tool architecture from Phases 5-7).

Operations match Task 8.1's three named functions exactly:
    days_to_expiry, notice_deadline, renewal_window

Design decision: operates at the Contract level (Contract.end_date,
Contract.notice_period_days), since every Contract has these fields
whether or not a Renewal record exists yet for it. `reference_date`
defaults to `date.today()` for real operational use ("as of today, is
this contract at risk?") - unlike Phase 3's synthetic-data generator,
which deliberately used a *fixed* reference date for reproducible
test data. Callers (including all tests here) may pass an explicit
`reference_date` to get fully deterministic results.
"""

import uuid
from collections.abc import Callable
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.models.contract import Contract
from app.db.session import SessionLocal
from app.tools.renewal_calculations import DEFAULT_RISK_WINDOW_BOUNDARIES, compute_notice_deadline
from app.tools.renewal_calculations import days_to_expiry as _days_to_expiry
from app.tools.renewal_calculations import renewal_window as _renewal_window

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use RenewalMonitoringTool (Phase 8).") from exc

Operation = Literal["days_to_expiry", "notice_deadline", "renewal_window"]


class RenewalMonitoringToolInput(BaseModel):
    operation: Operation = Field(description="Which capability to invoke.")
    contract_id: str = Field(description="Contract UUID.")
    reference_date: str | None = Field(
        default=None, description="ISO date to compute against; defaults to today if omitted."
    )
    urgent_boundary: int = Field(default=DEFAULT_RISK_WINDOW_BOUNDARIES[0])
    high_boundary: int = Field(default=DEFAULT_RISK_WINDOW_BOUNDARIES[1])
    medium_boundary: int = Field(default=DEFAULT_RISK_WINDOW_BOUNDARIES[2])


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid contract_id: {raw!r} is not a valid UUID") from exc


def _parse_reference_date(raw: str | None) -> date:
    return date.fromisoformat(raw) if raw else date.today()


class RenewalMonitoringTool(BaseTool):
    """Deterministic CrewAI tool exposing days_to_expiry / notice_deadline / renewal_window."""

    name: str = "RenewalMonitoringTool"
    description: str = (
        "Compute a contract's days-to-expiry, notice deadline, and renewal risk window "
        "deterministically from real Contract data. Never fabricates a date; reports evidence "
        "as unavailable when the contract lacks the required field."
    )
    args_schema: type[BaseModel] = RenewalMonitoringToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory

    # --- Capabilities (plain, directly unit-testable methods) ---

    def days_to_expiry(self, db: Session, contract_id: uuid.UUID, reference_date: date) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        if contract.end_date is None:
            return {"contract_id": str(contract_id), "days_to_expiry": None, "evidence_available": False}
        return {
            "contract_id": str(contract_id),
            "days_to_expiry": _days_to_expiry(contract.end_date, reference_date),
            "evidence_available": True,
        }

    def notice_deadline(self, db: Session, contract_id: uuid.UUID) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        if contract.end_date is None or contract.notice_period_days is None:
            return {"contract_id": str(contract_id), "notice_deadline": None, "evidence_available": False}
        return {
            "contract_id": str(contract_id),
            "notice_deadline": compute_notice_deadline(contract.end_date, contract.notice_period_days).isoformat(),
            "evidence_available": True,
        }

    def renewal_window(
        self,
        db: Session,
        contract_id: uuid.UUID,
        reference_date: date,
        boundaries: tuple[int, int, int] = DEFAULT_RISK_WINDOW_BOUNDARIES,
    ) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        if contract.end_date is None:
            return {"contract_id": str(contract_id), "renewal_window": None, "evidence_available": False}
        remaining = _days_to_expiry(contract.end_date, reference_date)
        return {
            "contract_id": str(contract_id),
            "days_to_expiry": remaining,
            "renewal_window": _renewal_window(remaining, boundaries=boundaries),
            "evidence_available": True,
        }

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = RenewalMonitoringToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        db = self._session_factory()
        try:
            contract_id = _parse_uuid(parsed.contract_id)
            reference_date = _parse_reference_date(parsed.reference_date)
            return self._dispatch(db, parsed, contract_id, reference_date)
        except ValueError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": f"unexpected error: {exc}"}
        finally:
            db.close()

    def _dispatch(
        self, db: Session, parsed: RenewalMonitoringToolInput, contract_id: uuid.UUID, reference_date: date
    ) -> dict:
        if parsed.operation == "days_to_expiry":
            result = self.days_to_expiry(db, contract_id, reference_date)
            return {"found": result is not None, "result": result}

        if parsed.operation == "notice_deadline":
            result = self.notice_deadline(db, contract_id)
            return {"found": result is not None, "result": result}

        if parsed.operation == "renewal_window":
            boundaries = (parsed.urgent_boundary, parsed.high_boundary, parsed.medium_boundary)
            result = self.renewal_window(db, contract_id, reference_date, boundaries=boundaries)
            return {"found": result is not None, "result": result}

        raise ValueError(f"unknown operation: {parsed.operation}")  # unreachable given Literal typing
