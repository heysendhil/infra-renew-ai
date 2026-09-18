"""Tests for RAG knowledge document loading (Task 11.1/11.2)."""

from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR, LoadedDocument, _parse_frontmatter, load_knowledge_documents

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]


KNOWLEDGE_DIR = DEFAULT_KNOWLEDGE_DIR


def test_parse_frontmatter_extracts_metadata_and_body():
    raw = (
        "---\n"
        "document_type: policy\n"
        "vendor: NetApp\n"
        "policy_area: storage\n"
        "source: knowledge/storage/example.md\n"
        "---\n\n"
        "Body text here."
    )
    metadata, body = _parse_frontmatter(raw)

    assert metadata == {
        "document_type": "policy",
        "vendor": "NetApp",
        "policy_area": "storage",
        "source": "knowledge/storage/example.md",
    }
    assert body == "Body text here."


def test_parse_frontmatter_handles_missing_frontmatter():
    raw = "Just plain text, no frontmatter."
    metadata, body = _parse_frontmatter(raw)

    assert metadata == {}
    assert body == raw


def test_parse_frontmatter_never_evaluates_content():
    # Frontmatter parsing is line-based key:value only - a value that
    # looks like code or an instruction is stored as plain text, never
    # executed or interpreted.
    raw = "---\ndocument_type: __import__('os').system('echo pwned')\n---\n\nbody"
    metadata, body = _parse_frontmatter(raw)

    assert metadata["document_type"] == "__import__('os').system('echo pwned')"
    assert body == "body"


def test_load_knowledge_documents_finds_all_seven_categories():
    documents = load_knowledge_documents(KNOWLEDGE_DIR)

    assert len(documents) >= 14
    categories = {doc.document_id.split("/")[0] for doc in documents}
    assert categories == {
        "procurement",
        "contracts",
        "storage",
        "backup",
        "lifecycle",
        "vendor_policies",
        "renewal_policies",
    }


def test_load_knowledge_documents_is_deterministically_ordered():
    first = load_knowledge_documents(KNOWLEDGE_DIR)
    second = load_knowledge_documents(KNOWLEDGE_DIR)

    assert [d.document_id for d in first] == [d.document_id for d in second]


def test_loaded_documents_have_required_metadata_fields():
    documents = load_knowledge_documents(KNOWLEDGE_DIR)

    for doc in documents:
        assert isinstance(doc, LoadedDocument)
        assert doc.document_id
        assert doc.document_type
        assert doc.policy_area
        assert doc.source
        assert doc.text.strip()


def test_conflicting_renewal_notice_documents_both_load():
    # Deliberately conflicting pair built for Task 11.5's "conflicting
    # documents" evaluation scenario - confirms both exist and load.
    documents = load_knowledge_documents(KNOWLEDGE_DIR)
    ids = {d.document_id for d in documents}

    assert "renewal_policies/renewal-approval-policy.md" in ids
    assert "renewal_policies/renewal-notice-timing-guide.md" in ids
