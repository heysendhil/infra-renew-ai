"""RAG evaluation (Task 22.3): "Measure retrieval relevance,
faithfulness, context quality and answer correctness. Use Ragas only
if useful and stable."

Ragas was evaluated and deliberately NOT used: (1) `CLAUDE.md`'s
Technology boundaries list Ragas under V1.5, and "faithfulness"/
"answer correctness" are LLM-as-judge metrics Ragas computes by
calling an LLM - which would be completely non-functional in this
environment (no LLM API key configured at all), making it neither
"useful" nor "stable" for this task's own stated condition. Retrieval
relevance and context quality, by contrast, are genuinely,
deterministically measurable against the real ChromaDB index with no
LLM at all - implemented directly here instead of through Ragas.

Per the LLM Validation Rule, faithfulness and answer correctness are
honestly reported as `measurable=False` with a stated reason, never
computed via a fabricated/mocked score.
"""

from dataclasses import dataclass

from app.tools.rag_tool import RAGTool


@dataclass(frozen=True)
class RetrievalRelevanceCase:
    query: str
    expected_document_id: str
    k: int = 3


@dataclass(frozen=True)
class RetrievalRelevanceResult:
    query: str
    expected_document_id: str
    retrieved_document_ids: list[str]
    hit: bool
    rank: int | None  # 1-based rank of the expected document, None if not retrieved


def measure_retrieval_relevance(tool: RAGTool, case: RetrievalRelevanceCase) -> RetrievalRelevanceResult:
    """Hit@k against the real ChromaDB index - no LLM involved. `hit`
    is genuinely computed from real retrieval results, never assumed."""
    hits = tool.search_knowledge(case.query, n_results=case.k)
    retrieved_ids = [h["document_id"] for h in hits]
    rank = retrieved_ids.index(case.expected_document_id) + 1 if case.expected_document_id in retrieved_ids else None
    return RetrievalRelevanceResult(
        query=case.query,
        expected_document_id=case.expected_document_id,
        retrieved_document_ids=retrieved_ids,
        hit=rank is not None,
        rank=rank,
    )


@dataclass(frozen=True)
class ContextQualityResult:
    query: str
    result_count: int
    all_have_source: bool
    all_have_nonempty_text: bool
    distances_are_ascending: bool  # ChromaDB should rank nearest-first


def measure_context_quality(tool: RAGTool, query: str, n_results: int = 5) -> ContextQualityResult:
    """Structural quality checks on real retrieved chunks - no LLM
    involved: does every chunk carry real provenance (a `source`), is
    its text genuinely non-empty, and is the ranking actually ordered
    by increasing distance (nearest first)."""
    hits = tool.search_knowledge(query, n_results=n_results)
    distances = [h["similarity_distance"] for h in hits]
    return ContextQualityResult(
        query=query,
        result_count=len(hits),
        all_have_source=all(bool(h.get("source")) for h in hits),
        all_have_nonempty_text=all(bool(h.get("chunk_text", "").strip()) for h in hits),
        distances_are_ascending=distances == sorted(distances),
    )


@dataclass(frozen=True)
class UnmeasurableMetric:
    metric: str
    measurable: bool
    reason: str


def faithfulness_status() -> UnmeasurableMetric:
    return UnmeasurableMetric(
        metric="faithfulness",
        measurable=False,
        reason=(
            "Faithfulness measures whether a GENERATED answer is supported by the retrieved evidence. "
            "No LLM ever generates an answer in this environment (no API key configured), so there is "
            "no generated output to measure faithfulness against. Never fabricated as a score."
        ),
    )


def answer_correctness_status() -> UnmeasurableMetric:
    return UnmeasurableMetric(
        metric="answer_correctness",
        measurable=False,
        reason=(
            "Answer correctness compares a GENERATED answer to a ground-truth answer. No LLM ever "
            "generates an answer in this environment. Never fabricated as a score."
        ),
    )
