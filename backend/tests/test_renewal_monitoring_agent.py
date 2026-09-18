"""Tests for the Renewal Monitoring Agent (Task 8.2).

No LLM API key is configured - construction/wiring only, as with
Phases 6-7's agents.
"""

from crewai import Agent, Task

from app.agents.renewal_monitoring_agent import (
    RENEWAL_MONITORING_AGENT_GOAL,
    RENEWAL_MONITORING_AGENT_ROLE,
    RenewalRiskAssessment,
    build_renewal_monitoring_agent,
    build_renewal_monitoring_agent_and_task,
    build_renewal_monitoring_task,
)
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_configurable_windows_goal():
    agent = build_renewal_monitoring_agent()

    assert agent.role == RENEWAL_MONITORING_AGENT_ROLE == "Renewal Timeline Monitor"
    assert "configurable" in agent.goal.lower()
    assert agent.goal == RENEWAL_MONITORING_AGENT_GOAL


def test_agent_is_wired_to_a_real_renewal_monitoring_tool():
    agent = build_renewal_monitoring_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], RenewalMonitoringTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_renewal_monitoring_agent()
    task = build_renewal_monitoring_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is RenewalRiskAssessment


def test_build_agent_and_task_convenience_function():
    agent, task = build_renewal_monitoring_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_renewal_monitoring_agent_and_task()

    assert agent.role == "Renewal Timeline Monitor"


def test_risk_assessment_schema_covers_all_named_windows():
    fields = RenewalRiskAssessment.model_fields
    assert {"days_to_expiry", "renewal_window", "notice_deadline", "evidence_available"}.issubset(fields.keys())


def test_risk_assessment_defaults_to_no_fabricated_evidence():
    assessment = RenewalRiskAssessment()

    assert assessment.evidence_available is False
    assert assessment.days_to_expiry is None
