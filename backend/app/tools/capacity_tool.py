"""CapacityTool (Task 9.1) - deterministic CrewAI tool.

Implements all five named capabilities: get_current_capacity(),
get_utilization(), get_historical_growth(), calculate_growth_rate(),
forecast_capacity(). See capacity_calculations.py's module docstring
for the honest handling of the missing historical-capacity-data
dependency - `get_historical_growth()` always reports unavailable for
a real asset, since no historical table exists in this schema.
"""

import uuid
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.models.asset import Asset
from app.db.session import SessionLocal
from app.tools.capacity_calculations import calculate_growth_rate as _calculate_growth_rate
from app.tools.capacity_calculations import forecast_capacity as _forecast_capacity
from app.tools.capacity_calculations import utilization_percent as _utilization_percent

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use CapacityTool (Phase 9, Task 9.1).") from exc

Operation = Literal[
    "get_current_capacity",
    "get_utilization",
    "get_historical_growth",
    "calculate_growth_rate",
    "forecast_capacity",
]


class CapacityToolInput(BaseModel):
    operation: Operation = Field(description="Which capability to invoke.")
    asset_id: str | None = Field(default=None, description="Asset UUID - for the asset-level operations.")
    previous_value: float | None = Field(default=None, description="For calculate_growth_rate.")
    current_value: float | None = Field(default=None, description="For calculate_growth_rate/forecast_capacity.")
    periods: float | None = Field(default=1, description="For calculate_growth_rate.")
    growth_rate_per_period: float | None = Field(default=None, description="For forecast_capacity.")
    periods_ahead: float | None = Field(default=None, description="For forecast_capacity.")


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid asset_id: {raw!r} is not a valid UUID") from exc


class CapacityTool(BaseTool):
    """Deterministic CrewAI tool exposing the five Capacity Tool capabilities."""

    name: str = "CapacityTool"
    description: str = (
        "Compute infrastructure asset capacity/utilization/growth/forecast deterministically. "
        "Operations: get_current_capacity, get_utilization, get_historical_growth, "
        "calculate_growth_rate, forecast_capacity. Never fabricates a metric - reports evidence "
        "as unavailable when the asset lacks the required data (e.g. no historical series exists)."
    )
    args_schema: type[BaseModel] = CapacityToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory

    # --- Asset-level capabilities ---

    def get_current_capacity(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            return None
        return {
            "asset_id": str(asset_id),
            "capacity_total": float(asset.capacity_total) if asset.capacity_total is not None else None,
            "capacity_usable": float(asset.capacity_usable) if asset.capacity_usable is not None else None,
            "capacity_unit": asset.capacity_unit,
            "evidence_available": asset.capacity_total is not None,
        }

    def get_utilization(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            return None
        utilized = float(asset.capacity_utilized) if asset.capacity_utilized is not None else None
        usable = float(asset.capacity_usable) if asset.capacity_usable is not None else None
        pct = _utilization_percent(utilized, usable)
        return {
            "asset_id": str(asset_id),
            "capacity_utilized": utilized,
            "capacity_usable": usable,
            "utilization_percent": pct,
            "evidence_available": pct is not None,
        }

    def get_historical_growth(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        """Always reports unavailable - no historical capacity table exists in this schema."""
        asset = db.get(Asset, asset_id)
        if asset is None:
            return None
        return {
            "asset_id": str(asset_id),
            "history": [],
            "evidence_available": False,
            "reason": (
                "No historical capacity time-series exists in the current schema "
                "(Phase 3.3 'Capacity metrics' was not implemented). Only a point-in-time "
                "snapshot is available via get_current_capacity/get_utilization."
            ),
        }

    # --- Pure calculations, exposed for completeness/consistency with the Tool interface ---

    def calculate_growth_rate(self, previous_value: float, current_value: float, periods: float = 1) -> float:
        return _calculate_growth_rate(previous_value, current_value, periods)

    def forecast_capacity(self, current_value: float, growth_rate_per_period: float, periods_ahead: float) -> float:
        return _forecast_capacity(current_value, growth_rate_per_period, periods_ahead)

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = CapacityToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        try:
            return self._dispatch(parsed)
        except ValueError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            return {"error": f"unexpected error: {exc}"}

    def _dispatch(self, parsed: CapacityToolInput) -> dict:
        if parsed.operation in ("get_current_capacity", "get_utilization", "get_historical_growth"):
            if not parsed.asset_id:
                raise ValueError(f"asset_id is required for {parsed.operation}")
            asset_id = _parse_uuid(parsed.asset_id)
            db = self._session_factory()
            try:
                method = getattr(self, parsed.operation)
                result = method(db, asset_id)
                return {"found": result is not None, "result": result}
            finally:
                db.close()

        if parsed.operation == "calculate_growth_rate":
            if parsed.previous_value is None or parsed.current_value is None:
                raise ValueError("previous_value and current_value are required for calculate_growth_rate")
            rate = self.calculate_growth_rate(parsed.previous_value, parsed.current_value, parsed.periods or 1)
            return {"growth_rate_per_period": rate}

        if parsed.operation == "forecast_capacity":
            if parsed.current_value is None or parsed.growth_rate_per_period is None or parsed.periods_ahead is None:
                raise ValueError(
                    "current_value, growth_rate_per_period, and periods_ahead are required for forecast_capacity"
                )
            forecast = self.forecast_capacity(parsed.current_value, parsed.growth_rate_per_period, parsed.periods_ahead)
            return {"forecast": forecast}

        raise ValueError(f"unknown operation: {parsed.operation}")  # unreachable given Literal typing
