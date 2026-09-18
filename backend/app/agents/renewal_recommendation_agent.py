"""Renewal Recommendation Agent (Task 14.1).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 14, Task 14.1: "Combine
Asset, Contract, Capacity, Vendor, RAG, Risk, Cost. Generate structured
recommendation containing: Asset, Current State, Contract State, Risk,
Evidence, Options, Cost Analysis, Assumptions, Recommended Next
Action, Human Approval Required. Do not present an AI recommendation
as an automatically authorized business decision."

Same live-LLM-execution limitation as every Agent since Phase 6:
RenewalRecommendationTool itself is fully deterministic and directly
unit testable (see test_renewal_recommendation_tool.py), but this
Agent's actual narrative synthesis into a `recommended_next_action`
has not been exercised against a live LLM.

`human_approval_required` is a hard invariant enforced by the Tool
itself (always True) - this Agent cannot override it, by construction
of `RenewalRecommendationOutput` below (the field has no way to be
set False from tool output, and the Task description explicitly
forbids treating any output as an authorized decision).
"""

from typing import Literal

from pydantic import BaseModel, Field

from app.tools.renewal_recommendation_tool import RenewalRecommendationTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "crewai is required to build the Renewal Recommendation Agent (Phase 14, Task 14.1)."
    ) from exc

RENEWAL_RECOMMENDATION_AGENT_ROLE = "Renewal Recommendation Specialist"
RENEWAL_RECOMMENDATION_AGENT_GOAL = (
    "Combine Asset, Contract, Capacity, Vendor, RAG, Risk, and Cost outputs into one structured "
    "recommendation (current state, contract state, risk, evidence, options, cost analysis, "
    "assumptions, recommended next action, human-approval flag). Never present the recommendation "
    "as an authorized decision."
)
RENEWAL_RECOMMENDATION_AGENT_BACKSTORY = (
    "You are the Renewal Recommendation Specialist for InfraRenew AI. RenewalRecommendationTool is "
    "your only source of evidence - it already combines Asset, Contract, Capacity, Vendor, RAG "
    "(policy), Risk, and Cost data for one asset. You reason over that combined, evidence-flagged "
    "payload to propose a recommended_next_action, citing the specific risk factors and cost "
    "options that support it. You never invent evidence the tool didn't provide, and you never "
    "claim your recommendation is an authorized business decision - human_approval_required is "
    "always true, and you state this explicitly every time, per InfraRenew AI's human-in-the-loop "
    "policy (CLAUDE.md's Safety rules: the AI may recommend, but must never automatically approve "
    "expenditure, renew contracts, or send vendor communications)."
)


class RenewalRecommendation(BaseModel):
    """Structured expected output for the Renewal Recommendation Task (Task 14.1)."""

    asset_id: str | None = Field(default=None)
    current_state: dict | None = Field(default=None)
    contract_state: dict | None = Field(default=None)
    risk: dict | None = Field(default=None)
    evidence: dict | None = Field(default=None)
    options: list[str] = Field(default_factory=list)
    cost_analysis: dict | None = Field(default=None)
    assumptions: list[str] = Field(default_factory=list)
    recommended_next_action: str | None = Field(
        default=None, description="Null when evidence is insufficient to recommend anything."
    )
    human_approval_required: Literal[True] = Field(
        default=True, description="Always true - never an automatically authorized decision."
    )


def build_renewal_recommendation_agent(tool: RenewalRecommendationTool | None = None) -> Agent:
    return Agent(
        role=RENEWAL_RECOMMENDATION_AGENT_ROLE,
        goal=RENEWAL_RECOMMENDATION_AGENT_GOAL,
        backstory=RENEWAL_RECOMMENDATION_AGENT_BACKSTORY,
        tools=[tool or RenewalRecommendationTool()],
        verbose=False,
    )


def build_renewal_recommendation_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using RenewalRecommendationTool only, build a recommendation for the given asset_id. "
            "Cite current_state, contract_state, risk, evidence, options, cost_analysis, and "
            "assumptions exactly as the tool reported them - never invent or adjust a value. "
            "Propose a recommended_next_action only when the cited evidence genuinely supports one; "
            "leave it null when evidence is insufficient or conflicting. human_approval_required "
            "must always be true and is never presented as an automatically authorized decision."
        ),
        expected_output=(
            "A structured RenewalRecommendation citing RenewalRecommendationTool's evidence for "
            "every claim, with human_approval_required always true."
        ),
        agent=agent,
        output_pydantic=RenewalRecommendation,
    )


def build_renewal_recommendation_agent_and_task(
    tool: RenewalRecommendationTool | None = None,
) -> tuple[Agent, Task]:
    agent = build_renewal_recommendation_agent(tool)
    task = build_renewal_recommendation_task(agent)
    return agent, task
