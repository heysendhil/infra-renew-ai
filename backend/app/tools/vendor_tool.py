"""VendorTool (Task 10.1) - deterministic CrewAI tool.

Capabilities (per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 10, Task 10.1):
    get_vendor(), get_vendor_lifecycle(), get_eol(), get_eos(),
    get_upgrade_options()

IMPORTANT - a real, deliberately-handled dependency gap:

Vendor is NOT a separate ORM entity in this repository - it is a
plain string (`Asset.vendor` / `Contract.vendor_name`). Master Task
2.3 ("Vendor model") and Task 3.4 ("Vendor lifecycle" - simulated EOL,
EOS, support availability, upgrade-path data) were never implemented
(documented as gaps in Phase 2's and Phase 3's own documentation). Per
this session's explicit Phase 10 instructions: "Do NOT invent a Vendor
model unless the Phase 10 master task explicitly requires one" - it
does not, so none was created. Instead, each capability was evaluated
against what real data actually exists:

- `get_vendor()` - FULLY implementable: aggregates real Asset/Contract
  rows by vendor name (asset count, contract count, categories).
- `get_eos()` - FULLY implementable: `Asset.support_end_date` is a
  real stored field, and `Asset.lifecycle_status` genuinely has an
  `END_OF_SUPPORT` enum value.
- `get_eol()` - PARTIALLY implementable: `Asset.lifecycle_status` has
  a real `END_OF_LIFE` enum value (so "is this asset at EOL?" is a
  real fact), but there is no `eol_date` column anywhere - a specific
  EOL *date* is honestly reported as unavailable, never fabricated.
- `get_vendor_lifecycle()` - implementable only as a real, derived
  breakdown of `Asset.lifecycle_status` counts across a vendor's
  assets - not the EOL/EOS/support-availability/upgrade-path dataset
  Task 3.4 would have provided (which does not exist).
- `get_upgrade_options()` - NOT implementable at all: nothing in the
  schema represents upgrade paths. Always reports evidence
  unavailable, honestly, for every asset - never a fabricated
  suggestion.
"""

import uuid
from collections import Counter
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.models.asset import Asset
from app.db.models.contract import Contract
from app.db.models.enums import LifecycleStatus
from app.db.session import SessionLocal

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use VendorTool (Phase 10, Task 10.1).") from exc

Operation = Literal["get_vendor", "get_vendor_lifecycle", "get_eol", "get_eos", "get_upgrade_options"]


class VendorToolInput(BaseModel):
    operation: Operation = Field(description="Which capability to invoke.")
    vendor_name: str | None = Field(default=None, description="Exact vendor name - for vendor-wide operations.")
    asset_id: str | None = Field(default=None, description="Asset UUID - for asset-level operations.")


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid asset_id: {raw!r} is not a valid UUID") from exc


class VendorTool(BaseTool):
    """Deterministic CrewAI tool exposing the five Vendor Tool capabilities."""

    name: str = "VendorTool"
    description: str = (
        "Look up vendor-related information deterministically. Operations: get_vendor, "
        "get_vendor_lifecycle, get_eol, get_eos, get_upgrade_options. Vendor is not a separate "
        "entity in this system - vendor-wide operations aggregate real Asset/Contract rows; "
        "get_upgrade_options and specific EOL dates are always reported as evidence-unavailable, "
        "since no such data exists in the database - never fabricated."
    )
    args_schema: type[BaseModel] = VendorToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory

    # --- Vendor-wide capabilities ---

    def get_vendor(self, db: Session, vendor_name: str) -> dict:
        assets = db.query(Asset).filter(Asset.vendor == vendor_name).all()
        contracts = db.query(Contract).filter(Contract.vendor_name == vendor_name).all()
        return {
            "vendor_name": vendor_name,
            "asset_count": len(assets),
            "contract_count": len(contracts),
            "asset_categories": sorted({a.category.value for a in assets}),
            "evidence_available": bool(assets or contracts),
        }

    def get_vendor_lifecycle(self, db: Session, vendor_name: str) -> dict:
        assets = db.query(Asset).filter(Asset.vendor == vendor_name).all()
        breakdown = Counter(a.lifecycle_status.value for a in assets)
        return {
            "vendor_name": vendor_name,
            "asset_count": len(assets),
            "lifecycle_status_breakdown": dict(breakdown),
            "evidence_available": bool(assets),
        }

    # --- Asset-level capabilities ---

    def get_eol(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            return None
        return {
            "asset_id": str(asset_id),
            "is_end_of_life": asset.lifecycle_status == LifecycleStatus.END_OF_LIFE,
            "eol_date": None,
            "eol_date_evidence_available": False,
            "reason": "No eol_date field exists in the database; only lifecycle_status is available.",
        }

    def get_eos(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            return None
        return {
            "asset_id": str(asset_id),
            "is_end_of_support": asset.lifecycle_status == LifecycleStatus.END_OF_SUPPORT,
            "support_end_date": asset.support_end_date.isoformat() if asset.support_end_date else None,
            "evidence_available": asset.support_end_date is not None,
        }

    def get_upgrade_options(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            return None
        return {
            "asset_id": str(asset_id),
            "upgrade_options": [],
            "evidence_available": False,
            "reason": "No upgrade-path data exists in the current schema (Phase 3.4 was not implemented).",
        }

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = VendorToolInput.model_validate(kwargs)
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

    def _dispatch(self, db: Session, parsed: VendorToolInput) -> dict:
        if parsed.operation in ("get_vendor", "get_vendor_lifecycle"):
            if not parsed.vendor_name:
                raise ValueError(f"vendor_name is required for {parsed.operation}")
            method = getattr(self, parsed.operation)
            return method(db, parsed.vendor_name)

        if parsed.operation in ("get_eol", "get_eos", "get_upgrade_options"):
            if not parsed.asset_id:
                raise ValueError(f"asset_id is required for {parsed.operation}")
            asset_id = _parse_uuid(parsed.asset_id)
            method = getattr(self, parsed.operation)
            result = method(db, asset_id)
            return {"found": result is not None, "result": result}

        raise ValueError(f"unknown operation: {parsed.operation}")  # unreachable given Literal typing
