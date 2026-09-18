"""ContractTool (Task 7.1) - deterministic CrewAI tool.

Capabilities (per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 7, Task 7.1):
    get_contract(), search_contracts(), get_renewal_date(),
    get_notice_period(), get_contract_cost(), get_auto_renewal_status()

Same architecture as AssetInventoryTool (Phase 5): direct SQLAlchemy
access, never the FastAPI HTTP API, never an LLM for filtering.

Design decisions (labeled explicitly):
- `get_contract_cost()` returns both `contract_value` (one-time/total)
  and `recurring_cost` (annual/periodic), plus `currency` - the master
  file says "cost" without specifying which Contract field it means,
  so both are returned rather than guessing one.
- `get_renewal_date()` returns `Contract.renewal_date` specifically
  (not `end_date`) since the model has both as distinct fields; when
  `renewal_date` is not set, the result explicitly reports it as
  unavailable rather than silently substituting `end_date`.
- `search_contracts()` uses explicit structured filters (contract_type,
  status, vendor_name, asset_id), never free text.
"""

import uuid
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.models.contract import Contract
from app.db.models.enums import ContractStatus, ContractType
from app.db.session import SessionLocal

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use ContractTool (Phase 7, Task 7.1).") from exc

Operation = Literal[
    "get_contract",
    "search_contracts",
    "get_renewal_date",
    "get_notice_period",
    "get_contract_cost",
    "get_auto_renewal_status",
]


class ContractToolInput(BaseModel):
    """Structured, typed input for ContractTool. No free-form query field."""

    operation: Operation = Field(description="Which capability to invoke.")
    contract_id: str | None = Field(default=None, description="Contract UUID - required for most operations.")
    contract_type: ContractType | None = Field(default=None, description="Exact contract type - for search_contracts.")
    status: ContractStatus | None = Field(default=None, description="Exact contract status - for search_contracts.")
    vendor_name: str | None = Field(default=None, description="Exact vendor name - for search_contracts.")
    asset_id: str | None = Field(default=None, description="Asset UUID - for search_contracts.")


def _to_dict(contract: Contract) -> dict:
    return {
        "id": str(contract.id),
        "contract_number": contract.contract_number,
        "name": contract.name,
        "contract_type": contract.contract_type.value,
        "asset_id": str(contract.asset_id),
        "vendor_name": contract.vendor_name,
        "start_date": contract.start_date.isoformat() if contract.start_date else None,
        "end_date": contract.end_date.isoformat() if contract.end_date else None,
        "renewal_date": contract.renewal_date.isoformat() if contract.renewal_date else None,
        "notice_period_days": contract.notice_period_days,
        "auto_renewal": contract.auto_renewal,
        "status": contract.status.value,
        "contract_value": float(contract.contract_value) if contract.contract_value is not None else None,
        "recurring_cost": float(contract.recurring_cost) if contract.recurring_cost is not None else None,
        "currency": contract.currency,
    }


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid id: {raw!r} is not a valid UUID") from exc


class ContractTool(BaseTool):
    """Deterministic CrewAI tool exposing the six Contract Tool capabilities."""

    name: str = "ContractTool"
    description: str = (
        "Look up contracts deterministically from the database. Operations: get_contract, "
        "search_contracts, get_renewal_date, get_notice_period, get_contract_cost, "
        "get_auto_renewal_status. Never fabricates a contract or a missing value."
    )
    args_schema: type[BaseModel] = ContractToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory

    # --- The six capabilities ---

    def get_contract(self, db: Session, contract_id: uuid.UUID) -> dict | None:
        contract = db.get(Contract, contract_id)
        return _to_dict(contract) if contract is not None else None

    def search_contracts(
        self,
        db: Session,
        *,
        contract_type: ContractType | None = None,
        status: ContractStatus | None = None,
        vendor_name: str | None = None,
        asset_id: uuid.UUID | None = None,
    ) -> list[dict]:
        query = db.query(Contract).order_by(Contract.name, Contract.id)
        if contract_type is not None:
            query = query.filter(Contract.contract_type == contract_type)
        if status is not None:
            query = query.filter(Contract.status == status)
        if vendor_name:
            query = query.filter(Contract.vendor_name == vendor_name)
        if asset_id is not None:
            query = query.filter(Contract.asset_id == asset_id)
        return [_to_dict(c) for c in query.all()]

    def get_renewal_date(self, db: Session, contract_id: uuid.UUID) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        return {
            "contract_id": str(contract.id),
            "renewal_date": contract.renewal_date.isoformat() if contract.renewal_date else None,
            "evidence_available": contract.renewal_date is not None,
        }

    def get_notice_period(self, db: Session, contract_id: uuid.UUID) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        return {
            "contract_id": str(contract.id),
            "notice_period_days": contract.notice_period_days,
            "evidence_available": contract.notice_period_days is not None,
        }

    def get_contract_cost(self, db: Session, contract_id: uuid.UUID) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        return {
            "contract_id": str(contract.id),
            "contract_value": float(contract.contract_value) if contract.contract_value is not None else None,
            "recurring_cost": float(contract.recurring_cost) if contract.recurring_cost is not None else None,
            "currency": contract.currency,
        }

    def get_auto_renewal_status(self, db: Session, contract_id: uuid.UUID) -> dict | None:
        contract = db.get(Contract, contract_id)
        if contract is None:
            return None
        return {"contract_id": str(contract.id), "auto_renewal": contract.auto_renewal}

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = ContractToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        db = self._session_factory()
        try:
            return self._dispatch(db, parsed)
        except ValueError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": f"unexpected error: {exc}"}
        finally:
            db.close()

    def _dispatch(self, db: Session, parsed: ContractToolInput) -> dict:
        if parsed.operation == "search_contracts":
            asset_id = _parse_uuid(parsed.asset_id) if parsed.asset_id else None
            contracts = self.search_contracts(
                db,
                contract_type=parsed.contract_type,
                status=parsed.status,
                vendor_name=parsed.vendor_name,
                asset_id=asset_id,
            )
            return {"count": len(contracts), "contracts": contracts}

        if not parsed.contract_id:
            raise ValueError(f"contract_id is required for {parsed.operation}")
        contract_id = _parse_uuid(parsed.contract_id)

        if parsed.operation == "get_contract":
            result = self.get_contract(db, contract_id)
            return {"found": result is not None, "contract": result}

        if parsed.operation == "get_renewal_date":
            result = self.get_renewal_date(db, contract_id)
            if result is None:
                return {"found": False, "result": None}
            return {"found": True, "result": result}

        if parsed.operation == "get_notice_period":
            result = self.get_notice_period(db, contract_id)
            if result is None:
                return {"found": False, "result": None}
            return {"found": True, "result": result}

        if parsed.operation == "get_contract_cost":
            result = self.get_contract_cost(db, contract_id)
            if result is None:
                return {"found": False, "result": None}
            return {"found": True, "result": result}

        if parsed.operation == "get_auto_renewal_status":
            result = self.get_auto_renewal_status(db, contract_id)
            if result is None:
                return {"found": False, "result": None}
            return {"found": True, "result": result}

        raise ValueError(f"unknown operation: {parsed.operation}")  # unreachable given Literal typing
