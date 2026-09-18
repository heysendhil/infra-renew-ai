"""Tests for the Asset Inventory Agent (Task 6.1).

No LLM API key is configured in this environment, so these tests
verify everything about the Agent/Task that does NOT require a live
`crew.kickoff()` call: correct role/goal, correct Tool wiring, and a
correctly structured output schema. See
docs/phases/phase-06-asset-inventory-agent/ for the documented
limitation this implies.

Task 6.2's evaluation scenarios live in
test_asset_agent_evaluation_scenarios.py.
"""

from crewai import Agent, Task

from app.agents.asset_inventory_agent import (
    ASSET_INVENTORY_AGENT_GOAL,
    ASSET_INVENTORY_AGENT_ROLE,
    AssetEvidence,
    AssetInventoryFindings,
    build_asset_inventory_agent,
    build_asset_inventory_agent_and_task,
    build_asset_inventory_task,
)
from app.tools.asset_inventory_tool import AssetInventoryTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_asset_inventory_agent()

    assert agent.role == ASSET_INVENTORY_AGENT_ROLE == "Infrastructure Asset Specialist"
    assert agent.goal == ASSET_INVENTORY_AGENT_GOAL == "Identify relevant infrastructure assets accurately."


def test_agent_is_a_genuine_crewai_agent():
    assert isinstance(build_asset_inventory_agent(), Agent)


def test_agent_has_backstory():
    assert build_asset_inventory_agent().backstory


def test_agent_is_wired_to_a_real_asset_inventory_tool():
    agent = build_asset_inventory_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], AssetInventoryTool)


def test_agent_accepts_an_injected_tool_instance():
    tool = AssetInventoryTool()
    agent = build_asset_inventory_agent(tool)

    assert agent.tools[0] is tool


def test_task_is_a_genuine_crewai_task():
    agent = build_asset_inventory_agent()
    task = build_asset_inventory_task(agent)

    assert isinstance(task, Task)


def test_task_is_bound_to_the_agent():
    agent = build_asset_inventory_agent()
    task = build_asset_inventory_task(agent)

    assert task.agent is agent


def test_task_has_structured_expected_output():
    agent = build_asset_inventory_agent()
    task = build_asset_inventory_task(agent)

    assert task.output_pydantic is AssetInventoryFindings


def test_task_description_requires_tool_based_evidence():
    agent = build_asset_inventory_agent()
    task = build_asset_inventory_task(agent)

    assert "AssetInventoryTool" in task.description
    assert "cite" in task.description.lower() or "guess" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_asset_inventory_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)
    assert task.agent is agent


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    # Explicitly proves the Agent/Task can be built with no API key
    # present - construction is lazy about LLM resolution.
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_asset_inventory_agent_and_task()

    assert agent.role == "Infrastructure Asset Specialist"
    assert task.output_pydantic is AssetInventoryFindings


# --- Structured output schema itself -------------------------------------------


def test_asset_evidence_schema_requires_traceable_fields():
    fields = AssetEvidence.model_fields
    assert {"asset_id", "name", "source_operation"}.issubset(fields.keys())


def test_asset_inventory_findings_schema_has_no_assets_found_flag():
    fields = AssetInventoryFindings.model_fields
    assert "no_assets_found" in fields
    assert "assets" in fields


def test_asset_inventory_findings_defaults_to_no_fabricated_assets():
    findings = AssetInventoryFindings()

    assert findings.assets == []
    assert findings.no_assets_found is False
