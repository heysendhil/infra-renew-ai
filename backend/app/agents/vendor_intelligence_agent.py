"""Vendor Intelligence Agent (Task 10.2).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 10, Task 10.2:
    "Analyze lifecycle and support implications."

Role/goal match docs/agents.md's existing Vendor Intelligence Agent
catalog entry ("Vendor Lifecycle Analyst"). Same live-LLM-execution
limitation as Phases 6-9. See vendor_tool.py's module docstring for
the real data-availability gaps this Agent's evidence must respect
(no upgrade-path data, no specific EOL date field).
"""

from pydantic import BaseModel, Field

from app.tools.vendor_tool import VendorTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Vendor Intelligence Agent (Phase 10, Task 10.2).") from exc

VENDOR_INTELLIGENCE_AGENT_ROLE = "Vendor Lifecycle Analyst"
VENDOR_INTELLIGENCE_AGENT_GOAL = "Analyze vendor lifecycle and support implications, never inventing missing data."
VENDOR_INTELLIGENCE_AGENT_BACKSTORY = (
    "You are the Vendor Lifecycle Analyst for InfraRenew AI. VendorTool is your only source of "
    "vendor data. Vendor is not a separate catalog in this system - you only know what can be "
    "derived from real Asset/Contract records. There is no upgrade-path dataset and no specific "
    "end-of-life date field - when VendorTool reports evidence unavailable for those, you say so "
    "explicitly rather than guessing a plausible-sounding date or upgrade path."
)


class VendorLifecycleAssessment(BaseModel):
    """Structured expected output for the Vendor Intelligence Task (Task 10.2)."""

    vendor_name: str | None = Field(default=None)
    asset_id: str | None = Field(default=None)
    is_end_of_life: bool | None = Field(default=None)
    is_end_of_support: bool | None = Field(default=None)
    support_end_date: str | None = Field(default=None)
    upgrade_options_evidence_available: bool = Field(default=False)
    eol_date_evidence_available: bool = Field(default=False)
    not_found: bool = Field(default=False)


def build_vendor_intelligence_agent(tool: VendorTool | None = None) -> Agent:
    return Agent(
        role=VENDOR_INTELLIGENCE_AGENT_ROLE,
        goal=VENDOR_INTELLIGENCE_AGENT_GOAL,
        backstory=VENDOR_INTELLIGENCE_AGENT_BACKSTORY,
        tools=[tool or VendorTool()],
        verbose=False,
    )


def build_vendor_intelligence_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Using VendorTool only, analyze the given vendor or asset's lifecycle and support "
            "implications. Report *_evidence_available=False rather than inventing an upgrade "
            "path or a specific EOL date when the tool cannot supply one."
        ),
        expected_output=(
            "A structured VendorLifecycleAssessment citing VendorTool for every value reported."
        ),
        agent=agent,
        output_pydantic=VendorLifecycleAssessment,
    )


def build_vendor_intelligence_agent_and_task(
    tool: VendorTool | None = None,
) -> tuple[Agent, Task]:
    agent = build_vendor_intelligence_agent(tool)
    task = build_vendor_intelligence_task(agent)
    return agent, task
