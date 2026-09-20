"""RenewalRecommendationTool (Task 14.1) - deterministic CrewAI tool.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 14, Task 14.1: "Combine
Asset, Contract, Capacity, Vendor, RAG, Risk, Cost. Generate structured
recommendation containing: Asset, Current State, Contract State, Risk,
Evidence, Options, Cost Analysis, Assumptions, Recommended Next
Action, Human Approval Required. Do not present an AI recommendation
as an automatically authorized business decision."

Design decision: composes the already-built Tools directly, same
pattern `RiskAssessmentTool` (Phase 12) and `CostOptimizationTool`
(Phase 13) established - including reusing those two Tools WHOLESALE
for the "Risk" and "Cost" inputs, rather than recomputing them. This
Tool adds Capacity and Vendor lookups of its own and assembles
everything into the exact structure Task 14.1 names.

IMPORTANT - a hard, code-enforced invariant, not left to LLM
discretion: `human_approval_required` is ALWAYS `True` and
`recommended_next_action` is left `None` at this layer. This Tool
never invents a recommendation - only the eventual Agent's real LLM
reasoning (Task 14.1's actual "generate a recommendation" step) may
propose `recommended_next_action`, and even then `human_approval_required`
cannot be overridden to `False` by anything built in this phase. This
is the literal, code-level enforcement of "Do not present an AI
recommendation as an automatically authorized business decision" -
the same kind of hard invariant Phase 13's `selected_option` used.
"""

import uuid
from collections.abc import Callable
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.capacity_tool import CapacityTool
from app.tools.contract_tool import ContractTool
from app.tools.cost_optimization_tool import CostOptimizationTool
from app.tools.finops_advisory_tool import FinOpsAdvisoryTool
from app.tools.rag_tool import RAGTool
from app.tools.risk_assessment_tool import RiskAssessmentTool
from app.tools.vendor_tool import VendorTool

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use RenewalRecommendationTool (Phase 14, Task 14.1).") from exc

OPTION_NAMES = ("renew_current", "renew_plus_expansion", "replace", "migration")


class RenewalRecommendationToolInput(BaseModel):
    operation: Literal["build_recommendation"] = "build_recommendation"
    asset_id: str = Field(description="Asset UUID to build a renewal recommendation for.")
    years: int = Field(default=3, gt=0)
    reference_date: str | None = Field(default=None)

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


class RenewalRecommendationTool(BaseTool):
    """Deterministic CrewAI tool combining Asset/Contract/Capacity/Vendor/RAG/
    Risk/Cost evidence into one structured recommendation payload. Never
    invents a recommendation or authorizes an action - human_approval_required
    is always True."""

    name: str = "RenewalRecommendationTool"
    description: str = (
        "Combine Asset, Contract, Capacity, Vendor, RAG (policy), Risk, and Cost evidence for one "
        "asset into a structured renewal recommendation payload (current state, contract state, "
        "risk, evidence, options, cost analysis, assumptions). recommended_next_action is left "
        "unset here - only an Agent's real reasoning may propose one. human_approval_required is "
        "always True and cannot be overridden - no recommendation is ever presented as an "
        "automatically authorized business decision."
    )
    args_schema: type[BaseModel] = RenewalRecommendationToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()
    _asset_tool: AssetInventoryTool = PrivateAttr()
    _contract_tool: ContractTool = PrivateAttr()
    _capacity_tool: CapacityTool = PrivateAttr()
    _vendor_tool: VendorTool = PrivateAttr()
    _rag_tool: RAGTool = PrivateAttr()
    _risk_tool: RiskAssessmentTool = PrivateAttr()
    _cost_tool: CostOptimizationTool = PrivateAttr()
    _finops_advisory_tool: FinOpsAdvisoryTool = PrivateAttr()

    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
        rag_tool: RAGTool | None = None,
        risk_tool: RiskAssessmentTool | None = None,
        cost_tool: CostOptimizationTool | None = None,
        finops_advisory_tool: FinOpsAdvisoryTool | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._session_factory = session_factory
        self._asset_tool = AssetInventoryTool(session_factory=session_factory)
        self._contract_tool = ContractTool(session_factory=session_factory)
        self._capacity_tool = CapacityTool(session_factory=session_factory)
        self._vendor_tool = VendorTool(session_factory=session_factory)
        self._rag_tool = rag_tool if rag_tool is not None else RAGTool()
        self._risk_tool = risk_tool if risk_tool is not None else RiskAssessmentTool(
            session_factory=session_factory, rag_tool=self._rag_tool
        )
        self._cost_tool = cost_tool if cost_tool is not None else CostOptimizationTool(session_factory=session_factory)
        self._finops_advisory_tool = (
            finops_advisory_tool if finops_advisory_tool is not None else FinOpsAdvisoryTool()
        )

    def build_recommendation(
        self,
        db: Session,
        asset_id: uuid.UUID,
        *,
        years: int = 3,
        reference_date: date | None = None,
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
        capacity = self._capacity_tool.get_utilization(db, asset_id)
        vendor_info = self._vendor_tool.get_vendor(db, asset["vendor"])
        risk = self._risk_tool.assess_risk(db, asset_id, reference_date)
        cost = self._cost_tool.compare_options(
            db,
            asset_id,
            years=years,
            expansion_additional_capacity=expansion_additional_capacity,
            expansion_cost_per_unit=expansion_cost_per_unit,
            replacement_purchase_cost=replacement_purchase_cost,
            replacement_support_cost_percent=replacement_support_cost_percent,
            migration_one_time_cost=migration_one_time_cost,
            migration_new_annual_cost=migration_new_annual_cost,
        )

        current_state = {
            "category": asset["category"],
            "vendor": asset["vendor"],
            "environment": asset["environment"],
            "lifecycle_status": asset["lifecycle_status"],
            "utilization_percent": capacity["utilization_percent"] if capacity else None,
            "capacity_evidence_available": bool(capacity and capacity["evidence_available"]),
        }

        contract_state = {
            "evidence_available": primary_contract is not None,
            "contract_id": primary_contract["id"] if primary_contract else None,
            "status": primary_contract["status"] if primary_contract else None,
            "end_date": primary_contract["end_date"] if primary_contract else None,
            "auto_renewal": primary_contract["auto_renewal"] if primary_contract else None,
        }

        cost_options_missing = sorted(
            name for name, option in cost["options"].items() if not option["evidence_available"]
        )
        # Phase 27: an external-system disagreement (real MCP client call,
        # RiskAssessmentTool's capacity factor) is an equally real
        # conflict source alongside the pre-existing internal
        # conflicting-policy-document case (Phase 11/23.3) - either one
        # alone is enough to flag conflicting_evidence_detected.
        external_conflict = risk["risk_factors"]["capacity"].get("external_conflict_detected", False)
        evidence = {
            "risk_missing_evidence_factors": risk["missing_evidence_factors"],
            "cost_missing_options": cost_options_missing,
            "policy_sources": risk["risk_factors"]["policy"]["sources"],
            "conflicting_evidence_detected": (
                risk["risk_factors"]["policy"]["multiple_sources_conflict_possible"] or external_conflict
            ),
            "vendor_evidence_available": vendor_info["evidence_available"],
        }

        assumptions: list[str] = []
        for option in cost["options"].values():
            assumptions.extend(option["assumptions"])

        # Phase 28: a real, read-only A2A call to an external (in this
        # project, simulated) FinOps Agent, which itself calls a Cloud
        # Optimization Agent one hop further - the master file's own
        # "InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization
        # Agent" example. Advisory-only evidence: it is added to
        # `evidence` below, never to `cost_analysis` or
        # `recommended_next_action` - it can never change a total_cost
        # figure or select an option, per Phase 28's own "no autonomous
        # financial or production actions" constraint.
        finops_advisory = self._finops_advisory_tool._run(asset_category=asset["category"])
        evidence["finops_advisory_available"] = finops_advisory["evidence_available"]

        return {
            "asset_id": str(asset_id),
            "found": True,
            "asset": current_state | {"asset_id": str(asset_id), "vendor_asset_count": vendor_info["asset_count"]},
            "current_state": current_state,
            "contract_state": contract_state,
            "risk": risk["risk_factors"],
            "evidence": evidence,
            "options": list(OPTION_NAMES),
            "cost_analysis": cost["options"],
            "finops_advisory": finops_advisory,
            "assumptions": assumptions,
            "recommended_next_action": None,  # never invented here - only real Agent reasoning may propose one
            "human_approval_required": True,  # hard invariant - never overridden
        }

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = RenewalRecommendationToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        try:
            asset_id = _parse_uuid(parsed.asset_id)
        except ValueError as exc:
            return {"error": str(exc)}

        reference_date = date.fromisoformat(parsed.reference_date) if parsed.reference_date else None

        db = self._session_factory()
        try:
            result = self.build_recommendation(
                db,
                asset_id,
                years=parsed.years,
                reference_date=reference_date,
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
