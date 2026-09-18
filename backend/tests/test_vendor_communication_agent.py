"""Tests for the Vendor Communication Agent (Task 15.1).

No LLM API key is configured - construction/wiring only, as with
Phases 6-14's agents. VendorCommunicationTool itself is fully
deterministic and genuinely tested elsewhere
(test_vendor_communication_tool.py).
"""

import pytest
from crewai import Agent, Task
from pydantic import ValidationError

from app.agents.vendor_communication_agent import (
    VENDOR_COMMUNICATION_AGENT_GOAL,
    VENDOR_COMMUNICATION_AGENT_ROLE,
    VendorCommunicationDraft,
    build_vendor_communication_agent,
    build_vendor_communication_agent_and_task,
    build_vendor_communication_task,
)
from app.tools.vendor_communication_tool import DRAFT_STATUS, VendorCommunicationTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_vendor_communication_agent()

    assert agent.role == VENDOR_COMMUNICATION_AGENT_ROLE == "Vendor Communication Drafter"
    assert agent.goal == VENDOR_COMMUNICATION_AGENT_GOAL
    assert "never sent automatically" in agent.goal.lower()


def test_role_matches_docs_agents_md_catalog_entry():
    # docs/agents.md's pre-existing Phase 15 row already names this
    # agent's role "Vendor Communication Drafter" - confirms this
    # implementation is consistent with the existing architecture
    # documentation.
    agent = build_vendor_communication_agent()
    assert agent.role == "Vendor Communication Drafter"


def test_agent_is_wired_to_a_real_vendor_communication_tool():
    agent = build_vendor_communication_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], VendorCommunicationTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_vendor_communication_agent()
    task = build_vendor_communication_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is VendorCommunicationDraft


def test_task_description_forbids_sending_and_inventing_facts():
    agent = build_vendor_communication_agent()
    task = build_vendor_communication_task(agent)

    assert "never send" in task.description.lower()
    assert "never invent or adjust" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_vendor_communication_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_vendor_communication_agent_and_task()

    assert agent.role == "Vendor Communication Drafter"


def test_draft_defaults_to_draft_status():
    draft = VendorCommunicationDraft()

    assert draft.status == DRAFT_STATUS == "DRAFT — HUMAN REVIEW REQUIRED"
    assert draft.evidence_available is False


def test_draft_status_cannot_be_anything_other_than_draft():
    with pytest.raises(ValidationError):
        VendorCommunicationDraft(status="SENT")


def test_build_vendor_communication_agent_accepts_injected_tool():
    custom_tool = VendorCommunicationTool()
    agent = build_vendor_communication_agent(tool=custom_tool)

    assert agent.tools[0] is custom_tool
