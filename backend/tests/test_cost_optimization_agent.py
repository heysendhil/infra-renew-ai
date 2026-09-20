"""Tests for the Cost Optimization Agent (Task 13.2).

No LLM API key is configured - construction/wiring only, as with
Phases 6-12's agents. CostOptimizationTool itself is fully
deterministic and genuinely tested elsewhere
(test_cost_optimization_tool.py).
"""

from crewai import Agent, Task

from app.agents.cost_optimization_agent import (
    COST_OPTIMIZATION_AGENT_GOAL,
    COST_OPTIMIZATION_AGENT_ROLE,
    CostComparison,
    CostOptionSummary,
    build_cost_optimization_agent,
    build_cost_optimization_agent_and_task,
    build_cost_optimization_task,
)
from app.tools.cost_optimization_tool import CostOptimizationTool
from app.tools.finops_advisory_tool import FinOpsAdvisoryTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_cost_optimization_agent()

    assert agent.role == COST_OPTIMIZATION_AGENT_ROLE == "Cost Analyst"
    assert agent.goal == COST_OPTIMIZATION_AGENT_GOAL
    assert "auto-select" in agent.goal.lower()


def test_role_matches_docs_agents_md_catalog_entry():
    # docs/agents.md's pre-existing Phase 13 row already names this
    # agent's role "Cost Analyst" - confirms this implementation is
    # consistent with the existing architecture documentation.
    agent = build_cost_optimization_agent()
    assert agent.role == "Cost Analyst"


def test_agent_is_wired_to_a_real_cost_optimization_tool():
    agent = build_cost_optimization_agent()

    # Phase 28: the Cost Optimization Agent also carries a real,
    # additional FinOpsAdvisoryTool (A2A) - CostOptimizationTool
    # remains its first, primary tool, unchanged.
    assert len(agent.tools) == 2
    assert isinstance(agent.tools[0], CostOptimizationTool)
    assert isinstance(agent.tools[1], FinOpsAdvisoryTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_cost_optimization_agent()
    task = build_cost_optimization_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is CostComparison


def test_task_description_forbids_recomputation_and_auto_selection():
    agent = build_cost_optimization_agent()
    task = build_cost_optimization_task(agent)

    assert "never recompute" in task.description.lower()
    assert "never set selected_option" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_cost_optimization_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_cost_optimization_agent_and_task()

    assert agent.role == "Cost Analyst"


def test_cost_comparison_defaults_to_no_fabricated_evidence():
    comparison = CostComparison()

    assert comparison.options == []
    assert comparison.selected_option is None


def test_cost_option_summary_defaults_to_evidence_unavailable():
    option = CostOptionSummary(option_name="replace")

    assert option.evidence_available is False
    assert option.total_cost is None


def test_build_cost_optimization_agent_accepts_injected_tool():
    custom_tool = CostOptimizationTool()
    agent = build_cost_optimization_agent(tool=custom_tool)

    assert agent.tools[0] is custom_tool
