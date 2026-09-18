"""Tests for the Knowledge/RAG Agent (Task 11.4).

No LLM API key is configured - construction/wiring only, as with
Phases 6-10's agents. RAGTool itself is genuinely live-tested
elsewhere (test_rag_tool.py); this file covers only that the Agent
and Task are correctly built and wired to it.
"""

from crewai import Agent, Task

from app.agents.knowledge_rag_agent import (
    KNOWLEDGE_RAG_AGENT_GOAL,
    KNOWLEDGE_RAG_AGENT_ROLE,
    KnowledgeAnswer,
    KnowledgeCitation,
    build_knowledge_rag_agent,
    build_knowledge_rag_agent_and_task,
    build_knowledge_rag_task,
)
from app.tools.rag_tool import RAGTool

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent]



def test_agent_has_required_role_and_goal():
    agent = build_knowledge_rag_agent()

    assert agent.role == KNOWLEDGE_RAG_AGENT_ROLE
    assert agent.goal == KNOWLEDGE_RAG_AGENT_GOAL
    assert "evidence" in agent.goal.lower()


def test_agent_is_wired_to_a_real_rag_tool():
    agent = build_knowledge_rag_agent()

    assert len(agent.tools) == 1
    assert isinstance(agent.tools[0], RAGTool)


def test_task_bound_to_agent_with_structured_output():
    agent = build_knowledge_rag_agent()
    task = build_knowledge_rag_task(agent)

    assert isinstance(task, Task)
    assert task.agent is agent
    assert task.output_pydantic is KnowledgeAnswer


def test_task_description_mentions_evidence_and_insufficient_evidence():
    agent = build_knowledge_rag_agent()
    task = build_knowledge_rag_task(agent)

    assert "evidence" in task.description.lower()
    assert "insufficient" in task.description.lower() or "evidence_sufficient" in task.description.lower()


def test_task_description_addresses_suspicious_document_content():
    agent = build_knowledge_rag_agent()
    task = build_knowledge_rag_task(agent)

    assert "suspicious" in task.description.lower() or "never follow" in task.description.lower()


def test_build_agent_and_task_convenience_function():
    agent, task = build_knowledge_rag_agent_and_task()

    assert isinstance(agent, Agent)
    assert isinstance(task, Task)


def test_agent_construction_does_not_require_an_llm_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    agent, task = build_knowledge_rag_agent_and_task()

    assert agent.role == KNOWLEDGE_RAG_AGENT_ROLE


def test_knowledge_answer_defaults_to_no_fabricated_evidence():
    answer = KnowledgeAnswer()

    assert answer.answer is None
    assert answer.citations == []
    assert answer.evidence_sufficient is False
    assert answer.conflicting_evidence_detected is False


def test_knowledge_citation_requires_traceable_fields():
    fields = KnowledgeCitation.model_fields
    assert "document_id" in fields
    assert "source" in fields
    assert "chunk_text" in fields


def test_build_knowledge_rag_agent_accepts_injected_tool():
    custom_tool = RAGTool(collection_factory=lambda: None)
    agent = build_knowledge_rag_agent(tool=custom_tool)

    assert agent.tools[0] is custom_tool
