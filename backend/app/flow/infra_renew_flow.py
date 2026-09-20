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
from contextlib import contextmanager
from datetime import date
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.crew.renewal_management_crew import build_renewal_management_crew
from app.db.session import SessionLocal
from app.observability.failure_classification import classify_crew_failure
from app.observability.logging_config import log_event, logged_step
from app.observability.tracing import traced_span
from app.security.evidence_messages import safety_notices
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.predictive_analytics_tool import PredictiveAnalyticsTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool
from app.tools.vendor_communication_tool import VendorCommunicationTool

# The real Crew agent sequence (backend/app/crew/renewal_management_crew.py,
# Phase 16) - reused here, and by the frontend's Phase 20 visualization,
# never re-invented. Per Phase 17's empirical finding, CrewAI's
# Process.sequential always attempts the first Task first, so when the
# Crew genuinely fails in this environment (no LLM API key), exactly
# agent 1 is logged "failed" and agents 2-11 "pending" (never reached) -
# the same honest, evidence-grounded inference Phase 20 already
# established for the frontend, now also emitted as structured logs.
CREW_AGENT_ROLES: tuple[str, ...] = (
    "Infrastructure Asset Specialist",
    "Contract Analyst",
    "Renewal Timeline Monitor",
    "Capacity Analyst",
    "Vendor Lifecycle Analyst",
    "Knowledge Retrieval Specialist",
    "Risk Analyst",
    "Cost Analyst",
    "Renewal Recommendation Specialist",
    "Vendor Communication Drafter",
    "Predictive Analyst",
)

try:
    from crewai.flow.flow import Flow, listen, start
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build InfraRenewFlow (Phase 17, Task 17.1).") from exc


class InfraRenewFlowState(BaseModel):
    # Step 1 - Receive request (populated by kickoff(inputs=...))
    investigation_id: str = ""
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
    # Task 22.1: "External quota failures must be distinguished from
    # application failures" - one of "application_error",
    # "external_quota_error", "external_api_error" (see
    # app/observability/failure_classification.py).
    crew_failure_category: str | None = None
    recommendation: dict[str, Any] | None = None
    communication_draft: dict[str, Any] | None = None
    # Phase 29: the Predictive Analyst's deterministic forecast output -
    # a separate, top-level field, matching communication_draft's own
    # pattern, since Predictive Intelligence is its own named master-file
    # phase, not a Task 14.1 recommendation sub-field.
    predictive_intelligence: dict[str, Any] | None = None

    # Step 5 - Validate evidence
    missing_evidence_factors: list[str] = Field(default_factory=list)
    conflicting_evidence_detected: bool = False
    # Task 23.2/23.3: the literal, human-readable notices derived from
    # the two fields above (app/security/evidence_messages.py) - never
    # a substitute for them, only a rendering of them.
    safety_notices: list[str] = Field(default_factory=list)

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

    @contextmanager
    def _observed_step(self, task_name: str):
        """One structured log line + one OTel span per Flow step
        (Task 21.1/21.2) - `investigation_id` and `task` populated,
        `agent` left null (a Flow step is not itself one agent)."""
        with traced_span(f"flow.{task_name}", attributes={"investigation_id": self.state.investigation_id}):
            with logged_step(
                message=f"flow step: {task_name}",
                investigation_id=self.state.investigation_id or None,
                task=task_name,
            ):
                yield

    # --- Step 1: Receive request ---

    @start()
    def receive_request(self) -> None:
        # kickoff(inputs={"asset_id": ..., "investigation_id": ..., ...})
        # already populated self.state via the typed InfraRenewFlowState -
        # this step just marks receipt.
        with self._observed_step("receive_request"):
            return None

    # --- Step 2: Validate input ---

    @listen(receive_request)
    def validate_input(self, _prev: None) -> None:
        with self._observed_step("validate_input"):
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

        with self._observed_step("load_data"):
            self._load_data_impl()
        return None

    def _load_data_impl(self) -> None:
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

        with self._observed_step("run_crew"):
            self._run_crew_impl()
        return None

    def _run_crew_impl(self) -> None:
        db = self._session_factory()
        try:
            asset_id = _parse_asset_id(self.state.asset_id)

            crew = build_renewal_management_crew(session_factory=lambda: db, rag_tool=self._rag_tool)
            self.state.crew_built = True

            # "LLM calls" telemetry (Task 21.2): a real span around the
            # real crew.kickoff() attempt. In this environment (no LLM
            # API key) this span's status is genuinely ERROR, with the
            # real exception recorded - never a fabricated success.
            try:
                with traced_span(
                    "crew.kickoff",
                    attributes={"investigation_id": self.state.investigation_id, "agent_count": len(CREW_AGENT_ROLES)},
                ):
                    crew.kickoff(inputs={"asset_id": self.state.asset_id})
                self.state.crew_kicked_off = True
            except Exception as exc:
                # Real, empirically-verified failure in this environment
                # (no LLM API key configured) - caught and honestly
                # recorded, never silently swallowed and never presented
                # as a successful live Crew run.
                self.state.crew_execution_failed = True
                self.state.crew_error = str(exc)
                self.state.crew_failure_category = classify_crew_failure(exc)
                # Task 22.1: "External quota failures must be
                # distinguished from application failures" - the
                # `status` field carries the real classification
                # (never a hard-coded assumption), reported as its own
                # log line distinct from the per-agent status lines
                # below, since it is a fact about the Crew-level
                # attempt, not about any one agent.
                log_event(
                    message="crew.kickoff failure classification",
                    investigation_id=self.state.investigation_id or None,
                    task="crew_kickoff",
                    status=self.state.crew_failure_category,
                    error=self.state.crew_error,
                    level=40,  # logging.ERROR
                )

            self._log_per_agent_status()

            # Deterministic fallback - the same evidence-combination
            # backbone the live Crew's Agents would rely on regardless,
            # already genuinely tested in Phases 12-16. This is what
            # populates the Flow's evidence/recommendation even when
            # the live Crew could not run. Each real Tool call gets its
            # own "tool execution" span/log (Task 21.1/21.2).
            cost_assumptions = {
                "replacement_purchase_cost": self.state.replacement_purchase_cost,
                "replacement_support_cost_percent": self.state.replacement_support_cost_percent,
                "expansion_additional_capacity": self.state.expansion_additional_capacity,
                "expansion_cost_per_unit": self.state.expansion_cost_per_unit,
                "migration_one_time_cost": self.state.migration_one_time_cost,
                "migration_new_annual_cost": self.state.migration_new_annual_cost,
            }
            recommendation_tool = RenewalRecommendationTool(session_factory=lambda: db, rag_tool=self._rag_tool)
            with traced_span("tool.RenewalRecommendationTool", attributes={"investigation_id": self.state.investigation_id}):
                with logged_step(
                    message="tool execution: RenewalRecommendationTool (deterministic fallback)",
                    investigation_id=self.state.investigation_id or None,
                    agent="Renewal Recommendation Specialist",
                    task="build_recommendation",
                ):
                    self.state.recommendation = recommendation_tool.build_recommendation(
                        db, asset_id, years=self.state.years, reference_date=self._reference_date, **cost_assumptions
                    )

            communication_tool = VendorCommunicationTool(session_factory=lambda: db)
            with traced_span("tool.VendorCommunicationTool", attributes={"investigation_id": self.state.investigation_id}):
                with logged_step(
                    message="tool execution: VendorCommunicationTool (deterministic fallback)",
                    investigation_id=self.state.investigation_id or None,
                    agent="Vendor Communication Drafter",
                    task="draft_message",
                ):
                    self.state.communication_draft = communication_tool.draft_message(
                        db, asset_id, "renewal_pricing_request"
                    )

            predictive_tool = PredictiveAnalyticsTool(session_factory=lambda: db)
            with traced_span("tool.PredictiveAnalyticsTool", attributes={"investigation_id": self.state.investigation_id}):
                with logged_step(
                    message="tool execution: PredictiveAnalyticsTool (deterministic fallback)",
                    investigation_id=self.state.investigation_id or None,
                    agent="Predictive Analyst",
                    task="forecast",
                ):
                    self.state.predictive_intelligence = predictive_tool.forecast(
                        db, asset_id, reference_date=self._reference_date
                    )
        finally:
            db.close()

    def _log_per_agent_status(self) -> None:
        """One structured log line per Crew agent (Task 21.1's `agent`
        field) - the same honest, CrewAI-execution-order-grounded
        inference Phase 20's frontend visualization already uses,
        ported here so it is also captured in structured logs, not
        only in the API response. Never claims an agent ran
        successfully when the real Crew never reached it."""
        if not self.state.crew_kicked_off and not self.state.crew_execution_failed:
            return  # crew_built is False, or the attempt hasn't concluded - nothing to log yet
        for index, role in enumerate(CREW_AGENT_ROLES):
            if self.state.crew_kicked_off:
                agent_status = "completed"
                agent_error = None
            elif index == 0:
                agent_status = "failed"
                agent_error = self.state.crew_error
            else:
                agent_status = "pending"
                agent_error = None
            log_event(
                message=f"agent status: {role}",
                investigation_id=self.state.investigation_id or None,
                agent=role,
                task="crew_execution",
                status=agent_status,
                error=agent_error,
            )

    # --- Step 5: Validate evidence ---

    @listen(run_crew)
    def validate_evidence(self, _prev: None) -> None:
        if self.state.stopped_at:
            return None

        with self._observed_step("validate_evidence"):
            recommendation = self.state.recommendation or {}
            evidence = recommendation.get("evidence", {})
            self.state.missing_evidence_factors = evidence.get("risk_missing_evidence_factors", [])
            self.state.conflicting_evidence_detected = bool(evidence.get("conflicting_evidence_detected", False))
            self.state.safety_notices = safety_notices(evidence)
        return None

    # --- Step 6: Generate final result ---

    @listen(validate_evidence)
    def generate_final_result(self, _prev: None) -> None:
        with self._observed_step("generate_final_result"):
            self._generate_final_result_impl()
        return None

    def _generate_final_result_impl(self) -> None:
        self.state.final_result = {
            "investigation_id": self.state.investigation_id or None,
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
            "crew_failure_category": self.state.crew_failure_category,
            "recommendation": self.state.recommendation,
            "communication_draft": self.state.communication_draft,
            "predictive_intelligence": self.state.predictive_intelligence,
            "missing_evidence_factors": self.state.missing_evidence_factors,
            "conflicting_evidence_detected": self.state.conflicting_evidence_detected,
            "safety_notices": self.state.safety_notices,
        }
        return None

    # --- Step 7: Human approval boundary ---

    @listen(generate_final_result)
    def human_approval_boundary(self, _prev: None) -> dict[str, Any]:
        with self._observed_step("human_approval_boundary"):
            # Hard invariant - the Flow never chains a recommendation into
            # an executed action, regardless of what happened upstream.
            self.state.human_approval_required = True
            if self.state.final_result is not None:
                self.state.final_result["human_approval_required"] = True
        return self.state.final_result
