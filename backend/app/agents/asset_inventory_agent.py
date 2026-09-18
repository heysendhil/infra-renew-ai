"""Asset Inventory Agent (Task 6.1).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 6, Task 6.1:
    Role: Infrastructure Asset Specialist
    Goal: Identify relevant infrastructure assets accurately.
    "Create corresponding Task with structured expected output.
    Agent must cite asset evidence from tool results."

Architecture (docs/architecture.md CrewAI Architecture):
    Agent = reasoning/orchestration. Tool = deterministic data access.
    The Agent never queries the database itself - it is only ever
    given `AssetInventoryTool` (Phase 5) to work with, and its Task's
    structured output requires every reported asset to trace back to
    an actual tool result.

Known limitation (see docs/phases/phase-06-asset-inventory-agent/):
    No LLM API key is configured in this environment, so the Agent's
    actual generated reasoning/citations have not been exercised
    through a live `crew.kickoff()` call. What IS verified here is
    everything that does not require a live LLM call: the Agent and
    Task are correctly constructed and wired to a real
    AssetInventoryTool instance, and (Task 6.2) that the Tool itself
    returns correct, non-fabricated data for every evaluation
    scenario an agent would need to cite as evidence.
"""

from pydantic import BaseModel, Field

from app.tools.asset_inventory_tool import AssetInventoryTool

try:
    from crewai import Agent, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "crewai is required to build the Asset Inventory Agent (Phase 6, Task 6.1)."
    ) from exc

ASSET_INVENTORY_AGENT_ROLE = "Infrastructure Asset Specialist"
ASSET_INVENTORY_AGENT_GOAL = "Identify relevant infrastructure assets accurately."
ASSET_INVENTORY_AGENT_BACKSTORY = (
    "You are the Infrastructure Asset Specialist for InfraRenew AI. You have access to "
    "AssetInventoryTool, the only source of truth for infrastructure asset data. You never "
    "guess, assume, or invent an asset, vendor, category, or date - every fact you report must "
    "come directly from a tool result. If the tool reports no match or 'not found', you say so "
    "explicitly rather than filling the gap with a plausible-sounding answer."
)


class AssetEvidence(BaseModel):
    """One asset fact the Agent is reporting, traceable to a tool result."""

    asset_id: str = Field(description="The Asset UUID exactly as returned by AssetInventoryTool.")
    name: str = Field(description="The Asset name exactly as returned by AssetInventoryTool.")
    source_operation: str = Field(
        description="Which AssetInventoryTool operation produced this evidence "
        "(find_asset, search_assets, get_asset_details, get_assets_by_vendor, get_assets_by_type)."
    )


class AssetInventoryFindings(BaseModel):
    """Structured expected output for the Asset Inventory Task (Task 6.1).

    Every entry in `assets` must be backed by an `AssetEvidence` entry
    citing the tool call that produced it - this is what "must cite
    asset evidence from tool results" means as a checkable structure,
    since the Agent's actual runtime behavior cannot be exercised
    without a live LLM in this environment (see module docstring).
    """

    assets: list[AssetEvidence] = Field(default_factory=list, description="Assets found, each cited to a tool call.")
    no_assets_found: bool = Field(
        default=False, description="True when the tool reported no match - never silently omitted."
    )
    summary: str = Field(default="", description="A short, evidence-only summary of what was found.")


def build_asset_inventory_agent(tool: AssetInventoryTool | None = None) -> Agent:
    """Construct the Asset Inventory Agent, wired to a real AssetInventoryTool.

    Does not require an LLM API key to construct (CrewAI resolves the
    LLM lazily, only at actual task execution time).
    """
    return Agent(
        role=ASSET_INVENTORY_AGENT_ROLE,
        goal=ASSET_INVENTORY_AGENT_GOAL,
        backstory=ASSET_INVENTORY_AGENT_BACKSTORY,
        tools=[tool or AssetInventoryTool()],
        verbose=False,
    )


def build_asset_inventory_task(agent: Agent) -> Task:
    """Construct the Task corresponding to the Asset Inventory Agent, with structured output."""
    return Task(
        description=(
            "Identify infrastructure assets matching the request, using AssetInventoryTool only. "
            "Cite the exact tool operation and result for every asset you report. If the tool finds "
            "nothing, report that explicitly instead of guessing."
        ),
        expected_output=(
            "A structured AssetInventoryFindings object: the list of matching assets (each cited to "
            "the AssetInventoryTool operation that returned it), or an explicit no_assets_found=True "
            "when nothing matched."
        ),
        agent=agent,
        output_pydantic=AssetInventoryFindings,
    )


def build_asset_inventory_agent_and_task(
    tool: AssetInventoryTool | None = None,
) -> tuple[Agent, Task]:
    agent = build_asset_inventory_agent(tool)
    task = build_asset_inventory_task(agent)
    return agent, task
