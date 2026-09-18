"""Cost Optimization Agent (Task 13.2).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 13, Task 13.2: "Compare:
Renew current, Renew + expansion, Replace, Migration assessment.
Output assumptions and calculations. Do not automatically approve an
option."

Same live-LLM-execution limitation as every Agent since Phase 6:
CostOptimizationTool itself is fully deterministic and directly unit
testable (see test_cost_optimization_tool.py), but this Agent's
actual reasoning over the four compared options has not been
exercised against a live LLM. All arithmetic is performed by
CostOptimizationTool/cost_calculations.py, never by the LLM - the
Agent only narrates and never re-derives a number.
"""

from pydantic import BaseModel, Field

from app.tools.cost_optimization_tool import CostOptimizationTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Cost Optimization Agent (Phase 13, Task 13.2).") from exc

COST_OPTIMIZATION_AGENT_ROLE = "Cost Analyst"
COST_OPTIMIZATION_AGENT_GOAL = (
    "Compare renew-current, renew+expansion, replace, and migration options using a "
    "deterministic cost engine; state assumptions and calculations; never auto-select an option."
)
COST_OPTIMIZATION_AGENT_BACKSTORY = (
    "You are the Cost Analyst for InfraRenew AI. CostOptimizationTool is your only source of "
    "cost data and arithmetic - you never calculate a total yourself, you only cite the numbers "
    "the tool already computed. When an option's evidence_available is False, you report it as "
    "not computable with the assumptions supplied, rather than guessing a figure. You always "
    "present all four options side by side with their stated assumptions and never decide which "
    "one to pursue - that decision belongs to a human, per InfraRenew AI's human-in-the-loop policy."
)


class CostOptionSummary(BaseModel):
    """One compared option, exactly as CostOptimizationTool reported it."""

    option_name: str = Field(description="e.g. 'renew_current', 'renew_plus_expansion', 'replace', 'migration'.")
    total_cost: float | None = Field(default=None, description="Null when evidence_available is False.")
    assumptions: list[str] = Field(default_factory=list)
    evidence_available: bool = Field(default=False)


class CostComparison(BaseModel):
    """Structured expected output for the Cost Optimization Task (Task 13.2)."""

    asset_id: str | None = Field(default=None)
    comparison_years: int | None = Field(default=None)
    options: list[CostOptionSummary] = Field(default_factory=list)
    selected_option: None = Field(default=None, description="Always null - never auto-selected.")


def build_cost_optimization_agent(tool: CostOptimizationTool | None = None) -> Agent:
    return Agent(
        role=COST_OPTIMIZATION_AGENT_ROLE,
        goal=COST_OPTIMIZATION_AGENT_GOAL,
        backstory=COST_OPTIMIZATION_AGENT_BACKSTORY,
        tools=[tool or CostOptimizationTool()],
        verbose=False,
    )


def build_cost_optimization_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using CostOptimizationTool only, compare renew_current, renew_plus_expansion, "
            "replace, and migration for the given asset_id. Cite every total_cost and assumption "
            "exactly as the tool reported them - never recompute or adjust a number. Set "
            "evidence_available=False on any option the tool reported unavailable, with its stated "
            "reason. Never set selected_option - that decision is never made automatically."
        ),
        expected_output="A structured CostComparison citing CostOptimizationTool's four options and their assumptions.",
        agent=agent,
        output_pydantic=CostComparison,
    )


def build_cost_optimization_agent_and_task(tool: CostOptimizationTool | None = None) -> tuple[Agent, Task]:
    agent = build_cost_optimization_agent(tool)
    task = build_cost_optimization_task(agent)
    return agent, task
