"""Tests for the Vendor Intelligence Agent (Task 10.2).

No LLM API key is configured - construction/wiring only, as with
Phases 6-9's agents.
"""

from crewai import Agent, Task

from app.agents.vendor_intelligence_agent import (
    VENDOR_INTELLIGENCE_AGENT_GOAL,
    VENDOR_INTELLIGENCE_AGENT_ROLE,
    VendorLifecycleAssessment,
    build_vendor_intelligence_agent,
    build_vendor_intelligence_agent_and_task,
    build_vendor_intelligence_task,
)
from app.tools.vendor_tool import VendorTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_vendor_intelligence_agent()

    assert agent.role == VENDOR_INTELLIGENCE_AGENT_ROLE == "Vendor Lifecycle Analyst"
    assert "lifecycle" in agent.goal.lower()
    assert "support" in agent.goal.lower()
    assert agent.goal == VENDOR_INTELLIGENCE_AGENT_GOAL


def test_role_matches_docs_agents_md_catalog_entry():
    # docs/agents.md already names this agent "Vendor Lifecycle Analyst"
    # (Phase 10 row) - confirms this implementation is consistent with
    # the pre-existing architecture documentation, not a new invention.
    agent = build_vendor_intelligence_agent()
    assert agent.role == "Vendor Lifecycle Analyst"


def test_agent_is_wired_to_a_real_vendor_tool():
    agent = build_vendor_intelligence_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], VendorTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_vendor_intelligence_agent()
    task = build_vendor_intelligence_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is VendorLifecycleAssessment


def test_build_agent_and_task_convenience_function():
    agent, task = build_vendor_intelligence_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_vendor_intelligence_agent_and_task()

    assert agent.role == "Vendor Lifecycle Analyst"


def test_assessment_schema_separates_eol_and_upgrade_evidence():
    fields = VendorLifecycleAssessment.model_fields
    assert "eol_date_evidence_available" in fields
    assert "upgrade_options_evidence_available" in fields


def test_assessment_defaults_to_no_fabricated_evidence():
    assessment = VendorLifecycleAssessment()

    assert assessment.eol_date_evidence_available is False
    assert assessment.upgrade_options_evidence_available is False
    assert assessment.is_end_of_life is None
