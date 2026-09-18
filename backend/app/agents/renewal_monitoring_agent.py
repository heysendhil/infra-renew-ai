"""Renewal Monitoring Agent (Task 8.2).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 8, Task 8.2:
    "Create Renewal Monitoring Agent with configurable risk windows:
    <30 days, 31-60 days, 61-120 days, >120 days"

Same architecture/limitations as Phases 6-7's agents: wired to
RenewalMonitoringTool only, no direct database access, and - because
no LLM API key is configured in this environment - construction and
tool-wiring are tested, live reasoning is not (see
docs/phases/phase-08-renewal-monitoring-agent/).
"""

from pydantic import BaseModel, Field

from app.tools.renewal_calculations import DEFAULT_RISK_WINDOW_BOUNDARIES
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Renewal Monitoring Agent (Phase 8, Task 8.2).") from exc

RENEWAL_MONITORING_AGENT_ROLE = "Renewal Timeline Monitor"
RENEWAL_MONITORING_AGENT_GOAL = (
    "Classify each contract's renewal risk window using configurable boundaries "
    "(<30, 31-60, 61-120, >120 days) based only on RenewalMonitoringTool results."
)
RENEWAL_MONITORING_AGENT_BACKSTORY = (
    "You are the Renewal Timeline Monitor for InfraRenew AI. RenewalMonitoringTool is your only "
    "source of days-to-expiry, notice-deadline, and renewal-window data. You never estimate or "
    "guess how many days remain - if the tool reports evidence unavailable (e.g. the contract has "
    "no end date), you report that explicitly rather than assuming a number."
)


class RenewalRiskAssessment(BaseModel):
    """Structured expected output for the Renewal Monitoring Task (Task 8.2)."""

    contract_id: str | None = Field(default=None)
    days_to_expiry: int | None = Field(default=None)
    renewal_window: str | None = Field(
        default=None, description="One of: <30 days, 31-60 days, 61-120 days, >120 days, expired, or null."
    )
    notice_deadline: str | None = Field(default=None)
    evidence_available: bool = Field(default=False)
    contract_not_found: bool = Field(default=False)


def build_renewal_monitoring_agent(
    tool: RenewalMonitoringTool | None = None,
) -> Agent:
    return Agent(
        role=RENEWAL_MONITORING_AGENT_ROLE,
        goal=RENEWAL_MONITORING_AGENT_GOAL,
        backstory=RENEWAL_MONITORING_AGENT_BACKSTORY,
        tools=[tool or RenewalMonitoringTool()],
        verbose=False,
    )


def build_renewal_monitoring_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using RenewalMonitoringTool only, compute the contract's days-to-expiry, notice "
            "deadline, and renewal risk window. Report evidence_available=False rather than "
            "guessing when the tool cannot compute a value."
        ),
        expected_output=(
            "A structured RenewalRiskAssessment citing RenewalMonitoringTool for every value, "
            f"using the risk windows {DEFAULT_RISK_WINDOW_BOUNDARIES} by default (configurable)."
        ),
        agent=agent,
        output_pydantic=RenewalRiskAssessment,
    )


def build_renewal_monitoring_agent_and_task(
    tool: RenewalMonitoringTool | None = None,
) -> tuple[Agent, Task]:
    agent = build_renewal_monitoring_agent(tool)
    task = build_renewal_monitoring_task(agent)
    return agent, task
