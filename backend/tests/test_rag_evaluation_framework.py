"""Task 22.3 — RAG evaluation: "Measure retrieval relevance,
faithfulness, context quality and answer correctness. Use Ragas only
if useful and stable."

Ragas deliberately not used - see app/evaluation/rag_evaluation.py's
module docstring for the real, evidence-based reason (it requires an
LLM this environment does not have). Retrieval relevance and context
quality are measured directly against a real, populated ChromaDB
collection - no LLM, no mocking. Faithfulness and answer correctness
are honestly reported as not measurable, never faked.
"""

import uuid

import chromadb
import pytest

from app.evaluation.rag_evaluation import (
    RetrievalRelevanceCase,
    answer_correctness_status,
    faithfulness_status,
    measure_context_quality,
    measure_retrieval_relevance,
)
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.tools.rag_tool import RAGTool

pytestmark = [pytest.mark.integration]


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"rag_eval_framework_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


# --- Retrieval relevance -------------------------------------------------

RELEVANCE_CASES = [
    RetrievalRelevanceCase(
        query="what utilization percentage is considered high risk for a SAN",
        expected_document_id="storage/san-capacity-planning-guide.md",
    ),
    RetrievalRelevanceCase(
        query="minimum notice period required before contract renewal deadline",
        expected_document_id="renewal_policies/renewal-approval-policy.md",
    ),
    RetrievalRelevanceCase(
        query="minimum notice period required before contract renewal deadline",
        expected_document_id="renewal_policies/renewal-notice-timing-guide.md",
    ),
]


def test_retrieval_relevance_hits_the_expected_document_for_known_relevant_queries(
    populated_rag_tool: RAGTool,
):
    for case in RELEVANCE_CASES:
        result = measure_retrieval_relevance(populated_rag_tool, case)
        assert result.hit is True, f"expected {case.expected_document_id!r} in results for {case.query!r}"
        assert result.rank is not None and result.rank <= case.k


def test_retrieval_relevance_reports_a_real_miss_for_an_unrelated_document_id(populated_rag_tool: RAGTool):
    # A genuinely wrong expected_document_id for this query - confirms
    # the metric correctly reports a miss rather than always "hit".
    case = RetrievalRelevanceCase(
        query="what utilization percentage is considered high risk for a SAN",
        expected_document_id="vendor_policies/preferred-vendor-engagement-policy.md",
    )
    result = measure_retrieval_relevance(populated_rag_tool, case)
    assert result.hit is False
    assert result.rank is None


# --- Context quality -------------------------------------------------------


def test_context_quality_every_result_has_real_provenance_and_nonempty_text(populated_rag_tool: RAGTool):
    result = measure_context_quality(populated_rag_tool, "renewal notice period", n_results=5)
    assert result.result_count == 5
    assert result.all_have_source is True
    assert result.all_have_nonempty_text is True


def test_context_quality_results_are_ranked_nearest_first(populated_rag_tool: RAGTool):
    result = measure_context_quality(populated_rag_tool, "backup retention policy", n_results=4)
    assert result.distances_are_ascending is True


def test_context_quality_empty_collection_reports_zero_results_not_an_error():
    client = chromadb.EphemeralClient()
    empty_collection = client.get_or_create_collection(name=f"rag_eval_empty_{uuid.uuid4().hex}")
    empty_tool = RAGTool(collection_factory=lambda: empty_collection)

    result = measure_context_quality(empty_tool, "any query")
    assert result.result_count == 0
    assert result.all_have_source is True  # vacuously true over zero results
    assert result.distances_are_ascending is True  # vacuously true


# --- Faithfulness / answer correctness - honestly unmeasurable -------------


def test_faithfulness_is_honestly_reported_unmeasurable_never_fabricated():
    status = faithfulness_status()
    assert status.measurable is False
    assert "LLM" in status.reason


def test_answer_correctness_is_honestly_reported_unmeasurable_never_fabricated():
    status = answer_correctness_status()
    assert status.measurable is False
    assert "LLM" in status.reason
