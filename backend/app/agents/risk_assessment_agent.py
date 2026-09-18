"""Risk Assessment Agent (Task 12.1).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 12, Task 12.1: "Combine
Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal
Timing, Vendor State and Policy into structured risk factors. Do not
invent evidence."

Same live-LLM-execution limitation as every Agent since Phase 6:
RiskAssessmentTool itself is fully deterministic and directly unit
testable (see test_risk_assessment_tool.py), but this Agent's actual
reasoning over the combined factors - producing an overall risk level
- has not been exercised against a live LLM.
"""

from pydantic import BaseModel, Field

from app.tools.risk_assessment_tool import RiskAssessmentTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Risk Assessment Agent (Phase 12, Task 12.1).") from exc

RISK_ASSESSMENT_AGENT_ROLE = "Risk Analyst"
RISK_ASSESSMENT_AGENT_GOAL = (
    "Combine Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal Timing, Vendor "
    "State and Policy evidence into structured risk factors. Never invent evidence."
)
RISK_ASSESSMENT_AGENT_BACKSTORY = (
    "You are the Risk Analyst for InfraRenew AI. RiskAssessmentTool is your only source of "
    "evidence - it already combines Asset, Contract, Capacity, Lifecycle, Business Criticality, "
    "Renewal Timing, Vendor State, and Policy data for one asset. You reason over that combined, "
    "evidence-flagged payload to determine an overall risk level and explain which factors drove "
    "it. When a factor's evidence_available is False, you say so explicitly rather than guessing "
    "a value. When RiskAssessmentTool flags multiple_sources_conflict_possible for policy "
    "evidence, you report the conflict rather than silently picking one source."
)


class RiskFactorSummary(BaseModel):
    """One risk factor as actually reported by RiskAssessmentTool, cited by name."""

    factor_name: str = Field(description="e.g. 'capacity', 'renewal_timing', 'vendor_state'.")
    evidence_available: bool
    summary: str | None = Field(default=None, description="Null when evidence_available is False.")


class RiskAssessment(BaseModel):
    """Structured expected output for the Risk Assessment Task (Task 12.1)."""

    asset_id: str | None = Field(default=None)
    overall_risk_level: str | None = Field(
        default=None, description="e.g. 'critical', 'high', 'medium', 'low'. Null when evidence is insufficient."
    )
    risk_factors: list[RiskFactorSummary] = Field(default_factory=list)
    missing_evidence_factors: list[str] = Field(default_factory=list)
    conflicting_evidence_detected: bool = Field(default=False)


def build_risk_assessment_agent(tool: RiskAssessmentTool | None = None) -> Agent:
    return Agent(
        role=RISK_ASSESSMENT_AGENT_ROLE,
        goal=RISK_ASSESSMENT_AGENT_GOAL,
        backstory=RISK_ASSESSMENT_AGENT_BACKSTORY,
        tools=[tool or RiskAssessmentTool()],
        verbose=False,
    )


def build_risk_assessment_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using RiskAssessmentTool only, assess risk for the given asset_id. Combine every "
            "returned risk factor into an overall_risk_level. Set evidence_available=False on any "
            "RiskFactorSummary whose underlying factor was reported unavailable by the tool - never "
            "invent a value for it. Set conflicting_evidence_detected=True when the tool reports "
            "multiple_sources_conflict_possible for policy evidence, rather than silently picking one."
        ),
        expected_output="A structured RiskAssessment citing RiskAssessmentTool's factors for every claim made.",
        agent=agent,
        output_pydantic=RiskAssessment,
    )


def build_risk_assessment_agent_and_task(tool: RiskAssessmentTool | None = None) -> tuple[Agent, Task]:
    agent = build_risk_assessment_agent(tool)
    task = build_risk_assessment_task(agent)
    return agent, task
