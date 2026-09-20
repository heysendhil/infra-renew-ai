"""Predictive Intelligence Agent (Phase 29).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 29 ("Predictive Renewal
Intelligence"): "Implement forecasting for: Capacity, Lifecycle,
Renewal timing, Cost, Replacement risk. Clearly distinguish: Historical
fact, Forecast, Assumption, AI-generated recommendation. Never present
forecasts as guaranteed outcomes."

This is a genuinely new, 11th agent - unlike Phase 27/28 (which each
extended one existing agent's tools list), Phase 29's forecasting
capability spans all five of Capacity/Lifecycle/Renewal-timing/Cost/
Replacement-risk, cutting across the Capacity, Vendor, Contract, and
Cost Analyst's own domains rather than belonging to any single one of
them - the same reasoning that makes it its own named master-file
phase, distinct from all ten before it.

Same live-LLM-execution limitation as every Agent since Phase 6:
PredictiveAnalyticsTool itself is fully deterministic and directly
unit/integration testable (see test_predictive_analytics_tool.py), but
this Agent's actual reasoning over the five forecasts - narrating them
without ever presenting one as a guaranteed outcome - has not been
exercised against a live LLM.
"""

from pydantic import BaseModel, Field

from app.tools.predictive_analytics_tool import PredictiveAnalyticsTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Predictive Intelligence Agent (Phase 29).") from exc

PREDICTIVE_INTELLIGENCE_AGENT_ROLE = "Predictive Analyst"
PREDICTIVE_INTELLIGENCE_AGENT_GOAL = (
    "Forecast capacity, lifecycle, renewal timing, cost, and replacement risk for an asset, "
    "clearly separating historical fact, assumption, and forecast; never present a forecast as a "
    "guaranteed outcome."
)
PREDICTIVE_INTELLIGENCE_AGENT_BACKSTORY = (
    "You are the Predictive Analyst for InfraRenew AI. PredictiveAnalyticsTool is your only "
    "source of forecasts - it already separates each of the five named dimensions into the real "
    "historical fact, any explicit assumption supplied, and the resulting forecast. You never "
    "invent an assumption the tool did not receive (e.g. a growth or escalation rate) - when a "
    "dimension's forecast evidence_available is False, you report it as not forecastable with the "
    "assumptions supplied, rather than guessing a number. You always state every forecast as an "
    "estimate, never as a guaranteed outcome, and you never propose an automatic replacement, "
    "purchase, or renewal decision - that decision belongs to a human, per InfraRenew AI's "
    "human-in-the-loop policy."
)


class ForecastDimensionSummary(BaseModel):
    """One of the five named forecast dimensions, exactly as
    PredictiveAnalyticsTool reported it."""

    dimension: str = Field(description="e.g. 'capacity', 'lifecycle', 'renewal_timing', 'cost', 'replacement_risk'.")
    evidence_available: bool
    summary: str | None = Field(default=None, description="Null when evidence_available is False.")


class PredictiveIntelligenceAssessment(BaseModel):
    """Structured expected output for the Predictive Intelligence Task (Phase 29)."""

    asset_id: str | None = Field(default=None)
    disclaimer: str | None = Field(default=None, description="Always states forecasts are estimates, never guaranteed.")
    forecasts: list[ForecastDimensionSummary] = Field(default_factory=list)
    ai_generated_recommendation: None = Field(default=None, description="Always null - never auto-generated here.")


def build_predictive_intelligence_agent(tool: PredictiveAnalyticsTool | None = None) -> Agent:
    return Agent(
        role=PREDICTIVE_INTELLIGENCE_AGENT_ROLE,
        goal=PREDICTIVE_INTELLIGENCE_AGENT_GOAL,
        backstory=PREDICTIVE_INTELLIGENCE_AGENT_BACKSTORY,
        tools=[tool or PredictiveAnalyticsTool()],
        verbose=False,
    )


def build_predictive_intelligence_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using PredictiveAnalyticsTool only, forecast capacity, lifecycle, renewal timing, "
            "cost, and replacement risk for the given asset_id. For each dimension, cite the real "
            "historical fact and any assumption exactly as the tool reported them - never recompute "
            "or invent either. Set evidence_available=False on any dimension the tool reported "
            "unavailable, with its stated reason. Always restate the tool's disclaimer verbatim. "
            "Never set ai_generated_recommendation - that field is never automatically populated."
        ),
        expected_output=(
            "A structured PredictiveIntelligenceAssessment citing PredictiveAnalyticsTool's five "
            "forecast dimensions and their assumptions, always including the disclaimer."
        ),
        agent=agent,
        output_pydantic=PredictiveIntelligenceAssessment,
    )


def build_predictive_intelligence_agent_and_task(
    tool: PredictiveAnalyticsTool | None = None,
) -> tuple[Agent, Task]:
    agent = build_predictive_intelligence_agent(tool)
    task = build_predictive_intelligence_task(agent)
    return agent, task
