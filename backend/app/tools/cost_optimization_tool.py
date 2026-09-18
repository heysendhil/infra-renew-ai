"""CostOptimizationTool (Task 13.2) - deterministic CrewAI tool.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 13, Task 13.2: "Compare:
Renew current, Renew + expansion, Replace, Migration assessment.
Output assumptions and calculations. Do not automatically approve an
option."

Design decision: composes ContractTool/AssetInventoryTool (Phases 5/7)
for real data, and Task 13.1's `cost_calculations.py` for the math -
same composition pattern `RiskAssessmentTool` established in Phase 12.

IMPORTANT - a real, deliberately-handled dependency gap: nothing in
the schema prices capacity expansion, a replacement asset, or a
migration (no `cost_per_unit`, no vendor price list, no migration-cost
table). `renew_current` is fully computable from real Contract data
alone. The other three options are computable ONLY when the caller
supplies the relevant assumption (e.g. `expansion_cost_per_unit`,
`replacement_purchase_cost`, `migration_one_time_cost`) - exactly
Task 13.2's own instruction to "output assumptions and calculations."
When an assumption is not supplied, that option is honestly reported
`evidence_available=False` with a stated reason, never a fabricated
number. This never auto-selects an option - it returns all four,
side by side, for a human or a later Agent to weigh.
"""

import uuid
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.contract_tool import ContractTool
from app.tools.cost_calculations import (
    annual_cost as _annual_cost,
)
from app.tools.cost_calculations import (
    capacity_expansion_cost as _capacity_expansion_cost,
)
from app.tools.cost_calculations import (
    migration_cost as _migration_cost,
)
from app.tools.cost_calculations import (
    multi_year_cost as _multi_year_cost,
)
from app.tools.cost_calculations import (
    support_cost as _support_cost,
)

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use CostOptimizationTool (Phase 13, Task 13.2).") from exc

DEFAULT_COMPARISON_YEARS = 3
DEFAULT_REPLACEMENT_SUPPORT_COST_PERCENT = 18.0


class CostOptimizationToolInput(BaseModel):
    operation: Literal["compare_options"] = "compare_options"
    asset_id: str = Field(description="Asset UUID to compare renewal options for.")
    years: int = Field(default=DEFAULT_COMPARISON_YEARS, gt=0, description="Comparison horizon in years.")
    annual_increase_rate: float = Field(default=0.0, ge=0)

    expansion_additional_capacity: float | None = Field(default=None)
    expansion_cost_per_unit: float | None = Field(default=None)

    replacement_purchase_cost: float | None = Field(default=None)
    replacement_support_cost_percent: float | None = Field(default=None)

    migration_one_time_cost: float | None = Field(default=None)
    migration_new_annual_cost: float | None = Field(default=None)


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid asset_id: {raw!r} is not a valid UUID") from exc


class CostOptimizationTool(BaseTool):
    """Deterministic CrewAI tool comparing renew-current / renew+expansion /
    replace / migration cost options for one asset. Never auto-selects an
    option; never fabricates a cost the schema/caller doesn't provide."""

    name: str = "CostOptimizationTool"
    description: str = (
        "Compare renew-current, renew+expansion, replace, and migration cost options for one "
        "asset over a multi-year horizon. Operation: compare_options(asset_id, years, "
        "annual_increase_rate, and optional expansion/replacement/migration assumptions). "
        "renew_current uses real contract data; the other three options require the caller to "
        "supply pricing assumptions (no expansion/replacement/migration pricing data exists in "
        "the schema) - reported evidence_available=False with a stated reason when omitted. "
        "Never auto-selects an option."
    )
    args_schema: type[BaseModel] = CostOptimizationToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()
    _asset_tool: AssetInventoryTool = PrivateAttr()
    _contract_tool: ContractTool = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory
        self._asset_tool = AssetInventoryTool(session_factory=session_factory)
        self._contract_tool = ContractTool(session_factory=session_factory)

    def compare_options(
        self,
        db: Session,
        asset_id: uuid.UUID,
        *,
        years: int = DEFAULT_COMPARISON_YEARS,
        annual_increase_rate: float = 0.0,
        expansion_additional_capacity: float | None = None,
        expansion_cost_per_unit: float | None = None,
        replacement_purchase_cost: float | None = None,
        replacement_support_cost_percent: float | None = None,
        migration_one_time_cost: float | None = None,
        migration_new_annual_cost: float | None = None,
    ) -> dict | None:
        asset = self._asset_tool.get_asset_details(db, asset_id)
        if asset is None:
            return None

        contracts = self._contract_tool.search_contracts(db, asset_id=asset_id)
        primary_contract = contracts[0] if contracts else None

        options = {
            "renew_current": self._renew_current_option(primary_contract, years, annual_increase_rate),
            "renew_plus_expansion": self._renew_plus_expansion_option(
                primary_contract,
                years,
                annual_increase_rate,
                expansion_additional_capacity,
                expansion_cost_per_unit,
            ),
            "replace": self._replace_option(
                years, annual_increase_rate, replacement_purchase_cost, replacement_support_cost_percent
            ),
            "migration": self._migration_option(
                years, annual_increase_rate, migration_one_time_cost, migration_new_annual_cost
            ),
        }

        return {
            "asset_id": str(asset_id),
            "found": True,
            "comparison_years": years,
            "currency": primary_contract["currency"] if primary_contract else asset.get("currency"),
            "options": options,
            "selected_option": None,  # never auto-selected - a human/later phase decides
        }

    # --- The four named options ---

    def _renew_current_option(self, contract: dict | None, years: int, annual_increase_rate: float) -> dict:
        if contract is None or contract["recurring_cost"] is None:
            return {
                "total_cost": None,
                "assumptions": [],
                "evidence_available": False,
                "reason": "No contract with a real recurring_cost exists for this asset.",
            }
        base_annual = _annual_cost(contract["recurring_cost"])
        total = _multi_year_cost(base_annual, years, annual_increase_rate)
        return {
            "annual_cost": base_annual,
            "total_cost": total,
            "assumptions": [f"annual_increase_rate={annual_increase_rate}"] if annual_increase_rate else [],
            "evidence_available": True,
        }

    def _renew_plus_expansion_option(
        self,
        contract: dict | None,
        years: int,
        annual_increase_rate: float,
        additional_capacity: float | None,
        cost_per_unit: float | None,
    ) -> dict:
        renew = self._renew_current_option(contract, years, annual_increase_rate)
        if not renew["evidence_available"]:
            return {
                "total_cost": None,
                "assumptions": [],
                "evidence_available": False,
                "reason": renew["reason"],
            }
        if additional_capacity is None or cost_per_unit is None:
            return {
                "total_cost": None,
                "assumptions": [],
                "evidence_available": False,
                "reason": (
                    "No per-unit expansion pricing data exists in the schema; "
                    "expansion_additional_capacity and expansion_cost_per_unit must be supplied."
                ),
            }
        expansion = _capacity_expansion_cost(additional_capacity, cost_per_unit)
        return {
            "renewal_total_cost": renew["total_cost"],
            "expansion_cost": expansion,
            "total_cost": renew["total_cost"] + expansion,
            "assumptions": [
                f"expansion_additional_capacity={additional_capacity}",
                f"expansion_cost_per_unit={cost_per_unit}",
            ],
            "evidence_available": True,
        }

    def _replace_option(
        self,
        years: int,
        annual_increase_rate: float,
        purchase_cost: float | None,
        support_cost_percent: float | None,
    ) -> dict:
        if purchase_cost is None:
            return {
                "total_cost": None,
                "assumptions": [],
                "evidence_available": False,
                "reason": "No replacement-asset purchase cost exists in the schema; replacement_purchase_cost must be supplied.",
            }
        percent = (
            support_cost_percent
            if support_cost_percent is not None
            else DEFAULT_REPLACEMENT_SUPPORT_COST_PERCENT
        )
        annual_support = _support_cost(purchase_cost, percent)
        support_total = _multi_year_cost(annual_support, years, annual_increase_rate)
        total = purchase_cost + support_total
        assumptions = [f"replacement_purchase_cost={purchase_cost}", f"replacement_support_cost_percent={percent}"]
        if support_cost_percent is None:
            assumptions.append(f"replacement_support_cost_percent defaulted to {DEFAULT_REPLACEMENT_SUPPORT_COST_PERCENT} (not supplied)")
        return {
            "purchase_cost": purchase_cost,
            "support_total_cost": support_total,
            "total_cost": total,
            "assumptions": assumptions,
            "evidence_available": True,
        }

    def _migration_option(
        self,
        years: int,
        annual_increase_rate: float,
        one_time_cost: float | None,
        new_annual_cost: float | None,
    ) -> dict:
        if one_time_cost is None or new_annual_cost is None:
            return {
                "total_cost": None,
                "assumptions": [],
                "evidence_available": False,
                "reason": (
                    "No migration cost data exists in the schema; migration_one_time_cost and "
                    "migration_new_annual_cost must be supplied."
                ),
            }
        total = _migration_cost(one_time_cost, new_annual_cost, years, annual_increase_rate)
        return {
            "total_cost": total,
            "assumptions": [
                f"migration_one_time_cost={one_time_cost}",
                f"migration_new_annual_cost={new_annual_cost}",
            ],
            "evidence_available": True,
        }

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = CostOptimizationToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        try:
            asset_id = _parse_uuid(parsed.asset_id)
        except ValueError as exc:
            return {"error": str(exc)}

        db = self._session_factory()
        try:
            result = self.compare_options(
                db,
                asset_id,
                years=parsed.years,
                annual_increase_rate=parsed.annual_increase_rate,
                expansion_additional_capacity=parsed.expansion_additional_capacity,
                expansion_cost_per_unit=parsed.expansion_cost_per_unit,
                replacement_purchase_cost=parsed.replacement_purchase_cost,
                replacement_support_cost_percent=parsed.replacement_support_cost_percent,
                migration_one_time_cost=parsed.migration_one_time_cost,
                migration_new_annual_cost=parsed.migration_new_annual_cost,
            )
            if result is None:
                return {"found": False, "asset_id": parsed.asset_id}
            return result
        except Exception as exc:  # controlled error, never fabricated data
            return {"error": f"unexpected error: {exc}"}
        finally:
            db.close()
