"""Tests for the Risk Assessment Agent (Task 12.1).

No LLM API key is configured - construction/wiring only, as with
Phases 6-11's agents. RiskAssessmentTool itself is fully deterministic
and genuinely tested elsewhere (test_risk_assessment_tool.py).
"""

from crewai import Agent, Task

from app.agents.risk_assessment_agent import (
    RISK_ASSESSMENT_AGENT_GOAL,
    RISK_ASSESSMENT_AGENT_ROLE,
    RiskAssessment,
    RiskFactorSummary,
    build_risk_assessment_agent,
    build_risk_assessment_agent_and_task,
    build_risk_assessment_task,
)
from app.tools.risk_assessment_tool import RiskAssessmentTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_risk_assessment_agent()

    assert agent.role == RISK_ASSESSMENT_AGENT_ROLE == "Risk Analyst"
    assert agent.goal == RISK_ASSESSMENT_AGENT_GOAL
    assert "invent evidence" in agent.goal.lower()


def test_role_matches_docs_agents_md_catalog_entry():
    # docs/agents.md's pre-existing Phase 12 row already names this
    # agent's role "Risk Analyst" - confirms this implementation is
    # consistent with the existing architecture documentation.
    agent = build_risk_assessment_agent()
    assert agent.role == "Risk Analyst"


def test_agent_is_wired_to_a_real_risk_assessment_tool():
    agent = build_risk_assessment_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], RiskAssessmentTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_risk_assessment_agent()
    task = build_risk_assessment_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is RiskAssessment


def test_task_description_addresses_missing_and_conflicting_evidence():
    agent = build_risk_assessment_agent()
    task = build_risk_assessment_task(agent)

    assert "evidence_available=false" in task.description.lower() or "unavailable" in task.description.lower()
    assert "conflicting_evidence_detected" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_risk_assessment_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_risk_assessment_agent_and_task()

    assert agent.role == "Risk Analyst"


def test_risk_assessment_defaults_to_no_fabricated_evidence():
    assessment = RiskAssessment()

    assert assessment.overall_risk_level is None
    assert assessment.risk_factors == []
    assert assessment.missing_evidence_factors == []
    assert assessment.conflicting_evidence_detected is False


def test_risk_factor_summary_requires_traceable_fields():
    fields = RiskFactorSummary.model_fields
    assert "factor_name" in fields
    assert "evidence_available" in fields


def test_build_risk_assessment_agent_accepts_injected_tool():
    custom_tool = RiskAssessmentTool()
    agent = build_risk_assessment_agent(tool=custom_tool)

    assert agent.tools[0] is custom_tool
