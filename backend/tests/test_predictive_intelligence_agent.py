"""Tests for the Predictive Intelligence Agent (Phase 29).

No LLM API key is configured - construction/wiring only, as with every
Agent since Phase 6. PredictiveAnalyticsTool itself is fully
deterministic and genuinely tested elsewhere
(test_predictive_analytics_tool.py).
"""

from crewai import Agent, Task

import pytest

from app.agents.predictive_intelligence_agent import (
    PREDICTIVE_INTELLIGENCE_AGENT_GOAL,
    PREDICTIVE_INTELLIGENCE_AGENT_ROLE,
    PredictiveIntelligenceAssessment,
    build_predictive_intelligence_agent,
    build_predictive_intelligence_agent_and_task,
    build_predictive_intelligence_task,
)
from app.tools.predictive_analytics_tool import PredictiveAnalyticsTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]


def test_agent_has_required_role_and_goal():
    agent = build_predictive_intelligence_agent()

    assert agent.role == PREDICTIVE_INTELLIGENCE_AGENT_ROLE == "Predictive Analyst"
    assert agent.goal == PREDICTIVE_INTELLIGENCE_AGENT_GOAL
    assert "guaranteed outcome" in agent.goal.lower()


def test_role_matches_docs_agents_md_catalog_entry():
    agent = build_predictive_intelligence_agent()
    assert agent.role == "Predictive Analyst"


def test_agent_is_wired_to_a_real_predictive_analytics_tool():
    agent = build_predictive_intelligence_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], PredictiveAnalyticsTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_predictive_intelligence_agent()
    task = build_predictive_intelligence_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is PredictiveIntelligenceAssessment


def test_task_description_forbids_inventing_assumptions_and_recommendations():
    agent = build_predictive_intelligence_agent()
    task = build_predictive_intelligence_task(agent)

    assert "never" in task.description.lower()
    assert "ai_generated_recommendation" in task.description


def test_build_agent_and_task_convenience_function():
    agent, task = build_predictive_intelligence_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_predictive_intelligence_agent_and_task()

    assert agent.role == "Predictive Analyst"


def test_predictive_intelligence_assessment_defaults_to_no_fabricated_recommendation():
    assessment = PredictiveIntelligenceAssessment()

    assert assessment.ai_generated_recommendation is None
    assert assessment.forecasts == []
