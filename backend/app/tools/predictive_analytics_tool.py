"""PredictiveAnalyticsTool (Phase 29) — deterministic CrewAI tool.

Per `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` Phase 29 ("Predictive Renewal
Intelligence"): "Implement forecasting for: Capacity, Lifecycle,
Renewal timing, Cost, Replacement risk. Clearly distinguish: Historical
fact, Forecast, Assumption, AI-generated recommendation. Never present
forecasts as guaranteed outcomes."

Composes the already-built Tools directly - the same pattern
`RiskAssessmentTool` (Phase 12) and `RenewalRecommendationTool`
(Phase 14) established - reusing `AssetInventoryTool`, `CapacityTool`,
`ContractTool`, `VendorTool`, `CostOptimizationTool` wholesale rather
than re-deriving their facts. Every one of the five named dimensions
below returns its real, current facts under `historical_fact`, any
caller-supplied assumption under `assumptions` (never invented - a
missing assumption means the forecast for that dimension honestly
reports `evidence_available: False`, exactly like a missing DB fact
would), and the computed projection under `forecast` - the master
file's own required three-way distinction, made structural, not just
documented. `ai_generated_recommendation` is always `None` at this
deterministic layer - the same hard, code-enforced invariant
`recommended_next_action`/`selected_option` already are (Phase 13/14)
- only a real Agent's live LLM reasoning may ever propose one.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import date

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.capacity_tool import CapacityTool
from app.tools.contract_tool import ContractTool
from app.tools.cost_optimization_tool import CostOptimizationTool
from app.tools.predictive_calculations import (
    FORECAST_DISCLAIMER,
    classify_replacement_risk,
    years_until_utilization_threshold,
)
from app.tools.renewal_calculations import compute_notice_deadline
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool
from app.tools.risk_assessment_tool import HIGH_UTILIZATION_THRESHOLD_PERCENT
from app.tools.vendor_tool import VendorTool

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use PredictiveAnalyticsTool (Phase 29).") from exc


class PredictiveAnalyticsToolInput(BaseModel):
    asset_id: str = Field(description="Asset UUID to forecast for.")
    reference_date: str | None = Field(default=None, description="ISO date to forecast from. Defaults to today.")
    years: int = Field(default=3, gt=0, description="Cost-forecast horizon, matching CostOptimizationTool's own.")

    assumed_annual_growth_percent: float | None = Field(
        default=None, description="Assumed capacity utilization growth, in percentage points per year. Never invented if omitted."
    )
    assumed_future_renewal_cycles: int = Field(
        default=1, ge=0, description="How many future renewal cycles to project notice deadlines for."
    )
    assumed_annual_cost_escalation_percent: float | None = Field(
        default=None, description="Assumed annual cost escalation/inflation rate. Never invented if omitted."
    )


class PredictiveAnalyticsTool(BaseTool):
    """Forecasts Capacity, Lifecycle, Renewal timing, Cost, and
    Replacement risk for one asset - every forecast built from this
    project's own real facts plus explicit, caller-supplied
    assumptions, never fabricated history. See module docstring."""

    name: str = "PredictiveAnalyticsTool"
    description: str = (
        "Forecast capacity utilization, lifecycle/support-end timing, renewal timing, cost, and "
        "replacement risk for an asset. Every forecast clearly separates real historical facts from "
        "explicit assumptions and the computed projection - never presents a forecast as a "
        "guaranteed outcome, and never invents an assumption (e.g. a growth rate) that was not "
        "supplied. Never auto-selects or approves anything."
    )
    args_schema: type[BaseModel] = PredictiveAnalyticsToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()
    _asset_tool: AssetInventoryTool = PrivateAttr()
    _capacity_tool: CapacityTool = PrivateAttr()
    _contract_tool: ContractTool = PrivateAttr()
    _renewal_tool: RenewalMonitoringTool = PrivateAttr()
    _vendor_tool: VendorTool = PrivateAttr()
    _cost_tool: CostOptimizationTool = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory
        self._asset_tool = AssetInventoryTool(session_factory=session_factory)
        self._capacity_tool = CapacityTool(session_factory=session_factory)
        self._contract_tool = ContractTool(session_factory=session_factory)
        self._renewal_tool = RenewalMonitoringTool(session_factory=session_factory)
        self._vendor_tool = VendorTool(session_factory=session_factory)
        self._cost_tool = CostOptimizationTool(session_factory=session_factory)

    def forecast(
        self,
        db: Session,
        asset_id: uuid.UUID,
        *,
        reference_date: date | None = None,
        years: int = 3,
        assumed_annual_growth_percent: float | None = None,
        assumed_future_renewal_cycles: int = 1,
        assumed_annual_cost_escalation_percent: float | None = None,
    ) -> dict | None:
        asset = self._asset_tool.get_asset_details(db, asset_id)
        if asset is None:
            return None
        reference_date = reference_date or date.today()

        return {
            "asset_id": str(asset_id),
            "found": True,
            "disclaimer": FORECAST_DISCLAIMER,
            "ai_generated_recommendation": None,  # never invented at this deterministic layer
            "capacity_forecast": self._capacity_forecast(db, asset_id, assumed_annual_growth_percent),
            "lifecycle_forecast": self._lifecycle_forecast(db, asset_id, reference_date),
            "renewal_timing_forecast": self._renewal_timing_forecast(
                db, asset_id, reference_date, assumed_future_renewal_cycles
            ),
            "cost_forecast": self._cost_forecast(db, asset_id, years, assumed_annual_cost_escalation_percent),
            "replacement_risk_forecast": self._replacement_risk_forecast(db, asset_id, reference_date, assumed_annual_growth_percent),
        }

    # --- Capacity ------------------------------------------------------

    def _capacity_forecast(self, db: Session, asset_id: uuid.UUID, assumed_annual_growth_percent: float | None) -> dict:
        utilization = self._capacity_tool.get_utilization(db, asset_id)
        current_pct = utilization["utilization_percent"] if utilization and utilization["evidence_available"] else None

        historical_fact = {"current_utilization_percent": current_pct, "evidence_available": current_pct is not None}
        assumptions = {"assumed_annual_growth_percent": assumed_annual_growth_percent}

        if current_pct is None or assumed_annual_growth_percent is None:
            return {
                "historical_fact": historical_fact,
                "assumptions": assumptions,
                "forecast": {"evidence_available": False, "years_until_high_utilization": None},
            }

        years_until = years_until_utilization_threshold(
            current_pct, assumed_annual_growth_percent, HIGH_UTILIZATION_THRESHOLD_PERCENT
        )
        return {
            "historical_fact": historical_fact,
            "assumptions": assumptions,
            "forecast": {
                "evidence_available": True,
                "years_until_high_utilization": years_until,
                "high_utilization_threshold_percent": HIGH_UTILIZATION_THRESHOLD_PERCENT,
            },
        }

    # --- Lifecycle -------------------------------------------------------

    def _lifecycle_forecast(self, db: Session, asset_id: uuid.UUID, reference_date: date) -> dict:
        eos = self._vendor_tool.get_eos(db, asset_id)
        historical_fact = {
            "support_end_date": eos["support_end_date"] if eos else None,
            "is_end_of_support_status": eos["is_end_of_support"] if eos else None,
            "evidence_available": bool(eos and eos["evidence_available"]),
        }

        if not eos or not eos["evidence_available"]:
            return {"historical_fact": historical_fact, "forecast": {"evidence_available": False, "days_until_support_end": None}}

        support_end_date = date.fromisoformat(eos["support_end_date"])
        days_until = (support_end_date - reference_date).days
        return {
            "historical_fact": historical_fact,
            "forecast": {
                "evidence_available": True,
                "days_until_support_end": days_until,
                "is_past_support_end": days_until < 0,
            },
        }

    # --- Renewal timing ---------------------------------------------------

    def _renewal_timing_forecast(
        self, db: Session, asset_id: uuid.UUID, reference_date: date, assumed_future_renewal_cycles: int
    ) -> dict:
        contracts = self._contract_tool.search_contracts(db, asset_id=asset_id)
        contract = contracts[0] if contracts else None

        historical_fact = {
            "contract_start_date": contract["start_date"] if contract else None,
            "contract_end_date": contract["end_date"] if contract else None,
            "notice_period_days": contract["notice_period_days"] if contract else None,
            "auto_renewal": contract["auto_renewal"] if contract else None,
            "evidence_available": contract is not None and contract.get("end_date") is not None,
        }
        assumptions = {"assumed_future_renewal_cycles": assumed_future_renewal_cycles}

        if not historical_fact["evidence_available"]:
            return {
                "historical_fact": historical_fact,
                "assumptions": assumptions,
                "forecast": {"evidence_available": False, "current_cycle_notice_deadline": None, "projected_future_notice_deadlines": []},
            }

        contract_id = uuid.UUID(contract["id"])
        notice = self._renewal_tool.notice_deadline(db, contract_id)
        current_deadline = notice["notice_deadline"] if notice and notice["evidence_available"] else None

        projected: list[str] = []
        can_project = (
            contract["auto_renewal"]
            and contract["notice_period_days"] is not None
            and contract["start_date"] is not None
        )
        if can_project:
            # An explicit assumption - future cycles are the SAME length
            # as the current, real, on-file term (end_date - start_date)
            # - never inferred from unobserved history.
            start_date = date.fromisoformat(contract["start_date"])
            end_date = date.fromisoformat(contract["end_date"])
            term_days = (end_date - start_date).days
            if term_days > 0:
                for cycle in range(1, assumed_future_renewal_cycles + 1):
                    future_end = date.fromordinal(end_date.toordinal() + term_days * cycle)
                    projected.append(compute_notice_deadline(future_end, contract["notice_period_days"]).isoformat())

        return {
            "historical_fact": historical_fact,
            "assumptions": assumptions,
            "forecast": {
                "evidence_available": True,
                "current_cycle_notice_deadline": current_deadline,
                "projected_future_notice_deadlines": projected,
            },
        }

    # --- Cost --------------------------------------------------------------

    def _cost_forecast(
        self, db: Session, asset_id: uuid.UUID, years: int, assumed_annual_cost_escalation_percent: float | None
    ) -> dict:
        # Reuses CostOptimizationTool's own, already-tested compounding
        # engine (Phase 13's `annual_increase_rate`, a fraction, e.g.
        # 0.05 for 5%) directly - never a parallel reimplementation of
        # the same escalation math under a different name.
        baseline = self._cost_tool.compare_options(db, asset_id, years=years)
        renew_current_baseline = baseline["options"].get("renew_current", {})
        base_cost = (
            renew_current_baseline.get("total_cost") if renew_current_baseline.get("evidence_available") else None
        )

        historical_fact = {"current_renew_total_cost": base_cost, "years": years, "evidence_available": base_cost is not None}
        assumptions = {"assumed_annual_cost_escalation_percent": assumed_annual_cost_escalation_percent}

        if base_cost is None or assumed_annual_cost_escalation_percent is None:
            return {
                "historical_fact": historical_fact,
                "assumptions": assumptions,
                "forecast": {"evidence_available": False, "escalated_total_cost": None},
            }

        escalated = self._cost_tool.compare_options(
            db, asset_id, years=years, annual_increase_rate=assumed_annual_cost_escalation_percent / 100
        )
        escalated_cost = escalated["options"]["renew_current"]["total_cost"]
        return {
            "historical_fact": historical_fact,
            "assumptions": assumptions,
            "forecast": {"evidence_available": True, "escalated_total_cost": escalated_cost},
        }

    # --- Replacement risk ----------------------------------------------------

    def _replacement_risk_forecast(
        self, db: Session, asset_id: uuid.UUID, reference_date: date, assumed_annual_growth_percent: float | None
    ) -> dict:
        lifecycle = self._lifecycle_forecast(db, asset_id, reference_date)
        capacity = self._capacity_forecast(db, asset_id, assumed_annual_growth_percent)

        days_until_support_end = lifecycle["forecast"].get("days_until_support_end")
        is_past_support_end = bool(lifecycle["forecast"].get("is_past_support_end"))
        years_until_high_utilization = capacity["forecast"].get("years_until_high_utilization")

        risk_level, contributing, missing = classify_replacement_risk(
            days_until_support_end=days_until_support_end,
            is_past_support_end=is_past_support_end,
            years_until_high_utilization=years_until_high_utilization,
        )
        return {
            "forecast": {
                "evidence_available": risk_level is not None,
                "risk_level": risk_level,
                "contributing_factors": contributing,
                "missing_evidence_factors": missing,
            },
        }

    # --- CrewAI invocation entrypoint ---------------------------------------

    def _run(self, **kwargs) -> dict:
        try:
            parsed = PredictiveAnalyticsToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        db = self._session_factory()
        try:
            asset_id = uuid.UUID(str(parsed.asset_id))
            reference_date = date.fromisoformat(parsed.reference_date) if parsed.reference_date else None
            result = self.forecast(
                db,
                asset_id,
                reference_date=reference_date,
                years=parsed.years,
                assumed_annual_growth_percent=parsed.assumed_annual_growth_percent,
                assumed_future_renewal_cycles=parsed.assumed_future_renewal_cycles,
                assumed_annual_cost_escalation_percent=parsed.assumed_annual_cost_escalation_percent,
            )
            if result is None:
                return {"asset_id": str(parsed.asset_id), "found": False}
            return result
        except ValueError as exc:
            return {"error": str(exc)}
        finally:
            db.close()
