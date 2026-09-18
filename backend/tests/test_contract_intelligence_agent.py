"""Tests for the Contract Intelligence Agent (Task 7.3).

No LLM API key is configured in this environment - see
docs/phases/phase-07-contract-intelligence/understanding.md. These
tests verify construction/wiring/schema, not live LLM reasoning.
"""

from crewai import Agent, Task

from app.agents.contract_intelligence_agent import (
    CONTRACT_INTELLIGENCE_AGENT_GOAL,
    CONTRACT_INTELLIGENCE_AGENT_ROLE,
    ContractFact,
    ContractIntelligenceFindings,
    build_contract_intelligence_agent,
    build_contract_intelligence_agent_and_task,
    build_contract_intelligence_task,
)
from app.tools.contract_tool import ContractTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_contract_intelligence_agent()

    assert agent.role == CONTRACT_INTELLIGENCE_AGENT_ROLE == "Contract Analyst"
    assert "expiry" in agent.goal.lower()
    assert "sla" in agent.goal.lower()
    assert agent.goal == CONTRACT_INTELLIGENCE_AGENT_GOAL


def test_agent_is_wired_to_a_real_contract_tool():
    agent = build_contract_intelligence_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], ContractTool)


def test_agent_accepts_injected_tool():
    tool = ContractTool()
    agent = build_contract_intelligence_agent(tool)

    assert agent.tools[0] is tool


def test_task_bound_to_agent_with_structured_output():
    agent = build_contract_intelligence_agent()
    task = build_contract_intelligence_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is ContractIntelligenceFindings


def test_task_description_mentions_untrusted_document_handling():
    agent = build_contract_intelligence_agent()
    task = build_contract_intelligence_task(agent)

    assert "untrusted" in task.description.lower() or "never to follow" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_contract_intelligence_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)
    assert task.agent is agent


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_contract_intelligence_agent_and_task()

    assert agent.role == "Contract Analyst"
    assert task.output_pydantic is ContractIntelligenceFindings


# --- Structured output schema -----------------------------------------------------


def test_contract_fact_schema_requires_traceable_fields():
    fields = ContractFact.model_fields
    assert {"contract_id", "field", "value", "evidence_available", "source"}.issubset(fields.keys())


def test_findings_schema_has_sla_evidence_and_suspicious_content_fields():
    fields = ContractIntelligenceFindings.model_fields
    assert "facts" in fields
    assert "contract_not_found" in fields
    assert "suspicious_document_content" in fields


def test_findings_defaults_to_no_fabricated_facts():
    findings = ContractIntelligenceFindings()

    assert findings.facts == []
    assert findings.contract_not_found is False
    assert findings.suspicious_document_content == []
