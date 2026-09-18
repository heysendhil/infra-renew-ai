"""Capacity Agent (Task 9.2).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 9, Task 9.2:
    "Analyze utilization, growth, projected requirement, capacity
    risk and renewal implications. Never invent missing metrics."

"Never invent missing metrics" is directly relevant here: since no
historical capacity data exists in this schema (see
capacity_calculations.py), this Agent's structured output must be
able to represent "growth/projection data unavailable" as a first-
class, explicit state - not a null that could be confused with "zero
growth." Same live-LLM-execution limitation as Phases 6-8.
"""

from pydantic import BaseModel, Field

from app.tools.capacity_tool import CapacityTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Capacity Agent (Phase 9, Task 9.2).") from exc

CAPACITY_AGENT_ROLE = "Capacity Analyst"
CAPACITY_AGENT_GOAL = (
    "Analyze utilization, growth, projected requirement, capacity risk, and renewal implications, "
    "never inventing a missing metric."
)
CAPACITY_AGENT_BACKSTORY = (
    "You are the Capacity Analyst for InfraRenew AI. CapacityTool is your only source of capacity "
    "data. Only a current, point-in-time snapshot exists for most assets - no historical growth "
    "series exists in the database yet. When CapacityTool reports evidence_available=False for "
    "growth or forecast data, you say so explicitly - you never estimate a plausible-sounding "
    "growth rate or trend from a single data point."
)


class CapacityAssessment(BaseModel):
    """Structured expected output for the Capacity Task (Task 9.2)."""

    asset_id: str | None = Field(default=None)
    capacity_total: float | None = Field(default=None)
    utilization_percent: float | None = Field(default=None)
    utilization_evidence_available: bool = Field(default=False)
    growth_evidence_available: bool = Field(
        default=False, description="True only if a real historical series supported a growth figure."
    )
    capacity_risk: str | None = Field(
        default=None, description="e.g. 'low', 'moderate', 'high' - only set when evidence supports it."
    )
    asset_not_found: bool = Field(default=False)


def build_capacity_agent(tool: CapacityTool | None = None) -> Agent:
    return Agent(
        role=CAPACITY_AGENT_ROLE,
        goal=CAPACITY_AGENT_GOAL,
        backstory=CAPACITY_AGENT_BACKSTORY,
        tools=[tool or CapacityTool()],
        verbose=False,
    )


def build_capacity_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using CapacityTool only, analyze the given asset's current capacity, utilization, "
            "and (if evidence exists) growth and forecast. Report growth_evidence_available=False "
            "rather than inventing a trend when the tool reports no historical data."
        ),
        expected_output=(
            "A structured CapacityAssessment citing CapacityTool for every value, with "
            "evidence-availability flags honestly reflecting what the tool actually returned."
        ),
        agent=agent,
        output_pydantic=CapacityAssessment,
    )


def build_capacity_agent_and_task(tool: CapacityTool | None = None) -> tuple[Agent, Task]:
    agent = build_capacity_agent(tool)
    task = build_capacity_task(agent)
    return agent, task
