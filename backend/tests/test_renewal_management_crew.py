"""Tests for the Renewal Management Crew (Task 16.1).

No LLM API key is configured - `Crew.kickoff()` is never run here.
These tests verify the Crew's actual structure: all 11 agents present
in the documented order (the original 10, Phases 6-15, plus Phase 29's
Predictive Analyst appended at the end), sequential process, each
Task correctly bound to its Agent, and the "agent handoffs"
(`task.context`) wired exactly per `docs/agents.md`'s documented
data-source relationships.
"""

import chromadb
from crewai import Agent, Crew, Process, Task
from crewai.utilities.constants import _NotSpecified

from app.crew.renewal_management_crew import CREW_AGENT_NAMES, build_renewal_management_crew
from app.tools.rag_tool import RAGTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.crew]


EXPECTED_ROLES = (
    "Infrastructure Asset Specialist",
    "Contract Analyst",
    "Renewal Timeline Monitor",
    "Capacity Analyst",
    "Vendor Lifecycle Analyst",
    "Knowledge Retrieval Specialist",
    "Risk Analyst",
    "Cost Analyst",
    "Renewal Recommendation Specialist",
    "Vendor Communication Drafter",
    "Predictive Analyst",
)


def _empty_rag_tool() -> RAGTool:
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name="crew_test_empty")
    return RAGTool(collection_factory=lambda: collection)


def test_crew_is_a_real_crewai_crew():
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    assert isinstance(crew, Crew)


def test_crew_uses_sequential_process():
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    assert crew.process == Process.sequential


def test_crew_has_all_eleven_named_agents_in_order():
    # Phase 29: an 11th agent, the Predictive Analyst, appended at the
    # end - the original 10 (Phases 6-15) are unchanged and unreordered.
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())

    assert len(crew.agents) == 11
    assert len(CREW_AGENT_NAMES) == 11
    assert [a.role for a in crew.agents] == list(EXPECTED_ROLES)


def test_crew_has_eleven_tasks_each_bound_to_its_agent():
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())

    assert len(crew.tasks) == 11
    for agent, task in zip(crew.agents, crew.tasks):
        assert isinstance(task, Task)
        assert isinstance(agent, Agent)
        assert task.agent is agent


def test_first_six_tasks_have_no_upstream_context():
    # Asset/Contract/Renewal/Capacity/Vendor/RAG are the base evidence-
    # gathering tasks - nothing upstream of them in this Crew.
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    first_six = crew.tasks[:6]

    for task in first_six:
        assert isinstance(task.context, _NotSpecified)


def test_risk_task_context_is_agents_one_through_six():
    # docs/agents.md: Risk Assessment Agent's primary data source is "Outputs of agents 1-6".
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    risk_task = crew.tasks[6]

    assert [t.agent.role for t in risk_task.context] == list(EXPECTED_ROLES[:6])


def test_cost_task_context_is_contract_and_capacity():
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    cost_task = crew.tasks[7]

    assert [t.agent.role for t in cost_task.context] == ["Contract Analyst", "Capacity Analyst"]


def test_recommendation_task_context_is_agents_one_through_eight():
    # docs/agents.md: Renewal Recommendation Agent's primary data source is "Outputs of agents 1-8".
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    recommendation_task = crew.tasks[8]

    assert [t.agent.role for t in recommendation_task.context] == list(EXPECTED_ROLES[:8])


def test_communication_task_context_is_agent_nine_only():
    # docs/agents.md: Vendor Communication Agent's primary data source is "Outputs of agent 9".
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())
    communication_task = crew.tasks[9]

    assert [t.agent.role for t in communication_task.context] == ["Renewal Recommendation Specialist"]


def test_crew_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())

    assert len(crew.agents) == 11


def test_all_eleven_agents_have_at_least_one_tool_and_only_capacity_and_cost_have_two():
    # Phase 27: the Capacity Agent gained a real, additional
    # ExternalStoragePlatformTool (MCP) alongside CapacityTool. Phase
    # 28: the Cost Analyst gained a real, additional FinOpsAdvisoryTool
    # (A2A) alongside CostOptimizationTool. Every other agent's tool
    # count is unchanged.
    crew = build_renewal_management_crew(rag_tool=_empty_rag_tool())

    two_tool_roles = {"Capacity Analyst", "Cost Analyst"}
    for agent in crew.agents:
        expected = 2 if agent.role in two_tool_roles else 1
        assert len(agent.tools) == expected, agent.role
