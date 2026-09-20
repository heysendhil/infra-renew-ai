"""Tests for the Capacity Agent (Task 9.2).

No LLM API key is configured - construction/wiring only, as with
Phases 6-8's agents.
"""

from crewai import Agent, Task

from app.agents.capacity_agent import (
    CAPACITY_AGENT_GOAL,
    CAPACITY_AGENT_ROLE,
    CapacityAssessment,
    build_capacity_agent,
    build_capacity_agent_and_task,
    build_capacity_task,
)
from app.tools.capacity_tool import CapacityTool
from app.tools.external_storage_platform_tool import ExternalStoragePlatformTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent, pytest.mark.mcp]



def test_agent_has_required_role_and_never_invent_goal():
    agent = build_capacity_agent()

    assert agent.role == CAPACITY_AGENT_ROLE == "Capacity Analyst"
    assert "never" in agent.goal.lower()
    assert agent.goal == CAPACITY_AGENT_GOAL


def test_agent_is_wired_to_a_real_capacity_tool():
    agent = build_capacity_agent()

    # Phase 27: the Capacity Agent also carries a real, additional
    # ExternalStoragePlatformTool (MCP) - CapacityTool remains its first,
    # primary tool, unchanged.
    assert len(agent.tools) == 2
    assert isinstance(agent.tools[0], CapacityTool)
    assert isinstance(agent.tools[1], ExternalStoragePlatformTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_capacity_agent()
    task = build_capacity_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is CapacityAssessment


def test_build_agent_and_task_convenience_function():
    agent, task = build_capacity_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_capacity_agent_and_task()

    assert agent.role == "Capacity Analyst"


def test_assessment_schema_distinguishes_utilization_and_growth_evidence():
    fields = CapacityAssessment.model_fields
    assert "utilization_evidence_available" in fields
    assert "growth_evidence_available" in fields


def test_assessment_defaults_to_no_fabricated_evidence():
    assessment = CapacityAssessment()

    assert assessment.utilization_evidence_available is False
    assert assessment.growth_evidence_available is False
    assert assessment.capacity_risk is None
