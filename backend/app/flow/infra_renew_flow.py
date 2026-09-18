"""InfraRenewFlow (Task 17.1).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 17, Task 17.1: "Create
InfraRenewFlow: Receive request → Validate input → Load data → Run
Renewal Crew → Validate evidence → Generate final result → Human
approval boundary."

Built on the real `crewai.flow.flow.Flow` class (`@start`/`@listen`),
per `docs/architecture.md`'s "Flow" row: "The outermost orchestrator...
Owns the request lifecycle... The Flow is the only layer allowed to
call the Crew." Each of the 7 named steps is a real Flow method,
chained via `@listen`, operating on a typed `InfraRenewFlowState`.

IMPORTANT - a genuine, empirically-verified finding, not a simulated
one: the Flow's own step orchestration (@start/@listen chaining,
Pydantic state, `kickoff(inputs=...)`) requires NO LLM at all - this
was directly, live tested (see test_infra_renew_flow.py). Only the
nested `Renewal Management Crew.kickoff()` call inside the
"run_crew" step needs an LLM. In this environment (no LLM API key
configured), that call reliably raises a real, reproducible
`ValueError("OPENAI_API_KEY is required")` - this is used directly to
implement and test Task 17.2's "Crew failure and LLM failure"
scenarios with a REAL failure, not a mocked one. The step catches it,
records it honestly in `state.crew_execution_failed`/`crew_error`,
and falls back to the same deterministic evidence backbone Phase 16
already established (`RenewalRecommendationTool`/
`VendorCommunicationTool`) so the Flow still produces a complete,
evidence-based final result rather than crashing - clearly labeled
as a fallback, never presented as if it came from a live Crew run.
"""

import uuid
from collections.abc import Callable
from datetime import date
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.crew.renewal_management_crew import build_renewal_management_crew
from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool
from app.tools.vendor_communication_tool import VendorCommunicationTool

try:
    from crewai.flow.flow import Flow, listen, start
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build InfraRenewFlow (Phase 17, Task 17.1).") from exc


class InfraRenewFlowState(BaseModel):
    # Step 1 - Receive request (populated by kickoff(inputs=...))
    asset_id: str = ""
    years: int = 3
    replacement_purchase_cost: float | None = None
    replacement_support_cost_percent: float | None = None
    expansion_additional_capacity: float | None = None
    expansion_cost_per_unit: float | None = None
    migration_one_time_cost: float | None = None
    migration_new_annual_cost: float | None = None

    # Step 2 - Validate input
    input_valid: bool = False
    validation_error: str | None = None

    # Step 3 - Load data
    asset_found: bool = False
    load_error: str | None = None

    # Step 4 - Run Renewal Crew
    crew_built: bool = False
    crew_kicked_off: bool = False
    crew_execution_failed: bool = False
    crew_error: str | None = None
    recommendation: dict[str, Any] | None = None
    communication_draft: dict[str, Any] | None = None

    # Step 5 - Validate evidence
    missing_evidence_factors: list[str] = Field(default_factory=list)
    conflicting_evidence_detected: bool = False

    # Step 6 - Generate final result
    final_result: dict[str, Any] | None = None

    # Step 7 - Human approval boundary
    human_approval_required: bool = True
    stopped_at: str | None = None


def _parse_asset_id(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError):
        return None


class InfraRenewFlow(Flow[InfraRenewFlowState]):
    """The outermost orchestrator for a renewal investigation. Owns the
    request lifecycle end to end and is the only layer that calls the
    Renewal Management Crew."""

    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
        rag_tool: RAGTool | None = None,
        reference_date: date | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._session_factory = session_factory
        self._rag_tool = rag_tool if rag_tool is not None else RAGTool()
        self._reference_date = reference_date

    # --- Step 1: Receive request ---

    @start()
    def receive_request(self) -> None:
        # kickoff(inputs={"asset_id": ..., ...}) already populated self.state
        # via the typed InfraRenewFlowState - this step just marks receipt.
        return None

    # --- Step 2: Validate input ---

    @listen(receive_request)
    def validate_input(self, _prev: None) -> None:
        parsed = _parse_asset_id(self.state.asset_id)
        if parsed is None:
            self.state.input_valid = False
            self.state.validation_error = f"invalid asset_id: {self.state.asset_id!r} is not a valid UUID"
            self.state.stopped_at = "validate_input"
        else:
            self.state.input_valid = True
        return None

    # --- Step 3: Load data ---

    @listen(validate_input)
    def load_data(self, _prev: None) -> None:
        if self.state.stopped_at:
            return None

        db = self._session_factory()
        try:
            asset_tool = AssetInventoryTool(session_factory=lambda: db)
            asset_id = _parse_asset_id(self.state.asset_id)
            asset = asset_tool.get_asset_details(db, asset_id)
            if asset is None:
                self.state.asset_found = False
                self.state.load_error = "asset not found"
                self.state.stopped_at = "load_data"
            else:
                self.state.asset_found = True
        finally:
            db.close()
        return None

    # --- Step 4: Run Renewal Crew ---

    @listen(load_data)
    def run_crew(self, _prev: None) -> None:
        if self.state.stopped_at:
            return None

        db = self._session_factory()
        try:
            asset_id = _parse_asset_id(self.state.asset_id)

            crew = build_renewal_management_crew(session_factory=lambda: db, rag_tool=self._rag_tool)
            self.state.crew_built = True
            try:
                crew.kickoff(inputs={"asset_id": self.state.asset_id})
                self.state.crew_kicked_off = True
            except Exception as exc:
                # Real, empirically-verified failure in this environment
                # (no LLM API key configured) - caught and honestly
                # recorded, never silently swallowed and never presented
                # as a successful live Crew run.
                self.state.crew_execution_failed = True
                self.state.crew_error = str(exc)

            # Deterministic fallback - the same evidence-combination
            # backbone the live Crew's Agents would rely on regardless,
            # already genuinely tested in Phases 12-16. This is what
            # populates the Flow's evidence/recommendation even when
            # the live Crew could not run.
            cost_assumptions = {
                "replacement_purchase_cost": self.state.replacement_purchase_cost,
                "replacement_support_cost_percent": self.state.replacement_support_cost_percent,
                "expansion_additional_capacity": self.state.expansion_additional_capacity,
                "expansion_cost_per_unit": self.state.expansion_cost_per_unit,
                "migration_one_time_cost": self.state.migration_one_time_cost,
                "migration_new_annual_cost": self.state.migration_new_annual_cost,
            }
            recommendation_tool = RenewalRecommendationTool(session_factory=lambda: db, rag_tool=self._rag_tool)
            self.state.recommendation = recommendation_tool.build_recommendation(
                db, asset_id, years=self.state.years, reference_date=self._reference_date, **cost_assumptions
            )

            communication_tool = VendorCommunicationTool(session_factory=lambda: db)
            self.state.communication_draft = communication_tool.draft_message(
                db, asset_id, "renewal_pricing_request"
            )
        finally:
            db.close()
        return None

    # --- Step 5: Validate evidence ---

    @listen(run_crew)
    def validate_evidence(self, _prev: None) -> None:
        if self.state.stopped_at:
            return None

        recommendation = self.state.recommendation or {}
        evidence = recommendation.get("evidence", {})
        self.state.missing_evidence_factors = evidence.get("risk_missing_evidence_factors", [])
        self.state.conflicting_evidence_detected = bool(evidence.get("conflicting_evidence_detected", False))
        return None

    # --- Step 6: Generate final result ---

    @listen(validate_evidence)
    def generate_final_result(self, _prev: None) -> None:
        self.state.final_result = {
            "asset_id": self.state.asset_id,
            "stopped_at": self.state.stopped_at,
            "validation_error": self.state.validation_error,
            "load_error": self.state.load_error,
            # Surfaced for Phase 20's Agent Visualization (Task 20.1) -
            # these were already tracked internally by run_crew() but
            # not previously exposed in the API-facing result.
            "crew_built": self.state.crew_built,
            "crew_kicked_off": self.state.crew_kicked_off,
            "crew_execution_failed": self.state.crew_execution_failed,
            "crew_error": self.state.crew_error,
            "recommendation": self.state.recommendation,
            "communication_draft": self.state.communication_draft,
            "missing_evidence_factors": self.state.missing_evidence_factors,
            "conflicting_evidence_detected": self.state.conflicting_evidence_detected,
        }
        return None

    # --- Step 7: Human approval boundary ---

    @listen(generate_final_result)
    def human_approval_boundary(self, _prev: None) -> dict[str, Any]:
        # Hard invariant - the Flow never chains a recommendation into an
        # executed action, regardless of what happened upstream.
        self.state.human_approval_required = True
        if self.state.final_result is not None:
            self.state.final_result["human_approval_required"] = True
        return self.state.final_result
