"""Tests for the Renewal Recommendation Agent (Task 14.1).

No LLM API key is configured - construction/wiring only, as with
Phases 6-13's agents. RenewalRecommendationTool itself is fully
deterministic and genuinely tested elsewhere
(test_renewal_recommendation_tool.py).
"""

import pytest
from crewai import Agent, Task
from pydantic import ValidationError

from app.agents.renewal_recommendation_agent import (
    RENEWAL_RECOMMENDATION_AGENT_GOAL,
    RENEWAL_RECOMMENDATION_AGENT_ROLE,
    RenewalRecommendation,
    build_renewal_recommendation_agent,
    build_renewal_recommendation_agent_and_task,
    build_renewal_recommendation_task,
)
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_renewal_recommendation_agent()

    assert agent.role == RENEWAL_RECOMMENDATION_AGENT_ROLE == "Renewal Recommendation Specialist"
    assert agent.goal == RENEWAL_RECOMMENDATION_AGENT_GOAL
    assert "authorized" in agent.goal.lower()


def test_role_matches_docs_agents_md_catalog_entry():
    # docs/agents.md's pre-existing Phase 14 row already names this
    # agent's role "Renewal Recommendation Specialist" - confirms this
    # implementation is consistent with the existing architecture
    # documentation.
    agent = build_renewal_recommendation_agent()
    assert agent.role == "Renewal Recommendation Specialist"


def test_agent_is_wired_to_a_real_renewal_recommendation_tool():
    agent = build_renewal_recommendation_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], RenewalRecommendationTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_renewal_recommendation_agent()
    task = build_renewal_recommendation_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is RenewalRecommendation


def test_task_description_forbids_treating_output_as_authorized():
    agent = build_renewal_recommendation_agent()
    task = build_renewal_recommendation_task(agent)

    assert "human_approval_required" in task.description.lower()
    assert "must always be true" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_renewal_recommendation_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_renewal_recommendation_agent_and_task()

    assert agent.role == "Renewal Recommendation Specialist"


def test_recommendation_defaults_to_no_fabricated_recommendation():
    recommendation = RenewalRecommendation()

    assert recommendation.recommended_next_action is None
    assert recommendation.options == []
    assert recommendation.assumptions == []


def test_recommendation_human_approval_required_cannot_be_false():
    with pytest.raises(ValidationError):
        RenewalRecommendation(human_approval_required=False)


def test_build_renewal_recommendation_agent_accepts_injected_tool():
    custom_tool = RenewalRecommendationTool()
    agent = build_renewal_recommendation_agent(tool=custom_tool)

    assert agent.tools[0] is custom_tool
