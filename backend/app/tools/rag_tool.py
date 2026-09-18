"""RAGTool (Task 11.3) - deterministic-from-the-same-index CrewAI tool.

Implements search_knowledge(), returning relevant chunks, metadata,
source identifiers, and similarity information - exactly as the
master file specifies.

"Deterministic" here means: retrieval against the same indexed data
with the same query always returns the same ranked results (verified
by a repeated-query test) - not that the embedding model itself is a
hand-written deterministic function (it is a real, local ML model,
per docs/phases/phase-11-rag-knowledge-base/understanding.md's
documented deviation from OpenAI embeddings).

Unlike Phases 5-10's Tools, this one is genuinely, live testable end
to end - no LLM API key is needed for embedding or vector search,
only for an eventual Agent's reasoning over the results (Task 11.4).
"""

from collections.abc import Callable
from typing import Literal

from chromadb.api.models.Collection import Collection
from pydantic import BaseModel, Field, PrivateAttr

from app.rag.chroma_client import get_chroma_client, get_knowledge_collection

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use RAGTool (Phase 11, Task 11.3).") from exc


class RAGToolInput(BaseModel):
    operation: Literal["search_knowledge"] = "search_knowledge"
    query: str = Field(description="The natural-language question to search the knowledge base for.")
    n_results: int = Field(default=5, gt=0, le=20)
    policy_area: str | None = Field(default=None, description="Optional exact policy_area filter.")
    vendor: str | None = Field(default=None, description="Optional exact vendor filter.")


def _default_collection_factory() -> Collection:
    return get_knowledge_collection(get_chroma_client())


class RAGTool(BaseTool):
    """CrewAI tool wrapping search_knowledge() over the ChromaDB knowledge collection."""

    name: str = "RAGTool"
    description: str = (
        "Search the InfraRenew AI knowledge base (policies, procedures, vendor/storage/backup/"
        "lifecycle/renewal guidance) for relevant evidence. Returns ranked chunks with metadata "
        "and similarity scores. Never fabricates a result - if nothing relevant is indexed, "
        "returns an empty result list."
    )
    args_schema: type[BaseModel] = RAGToolInput

    _collection_factory: Callable[[], Collection] = PrivateAttr()

    def __init__(self, collection_factory: Callable[[], Collection] = _default_collection_factory, **kwargs):
        super().__init__(**kwargs)
        self._collection_factory = collection_factory

    def search_knowledge(
        self,
        query: str,
        *,
        n_results: int = 5,
        policy_area: str | None = None,
        vendor: str | None = None,
    ) -> list[dict]:
        collection = self._collection_factory()

        where: dict | None = None
        conditions = []
        if policy_area:
            conditions.append({"policy_area": policy_area})
        if vendor:
            conditions.append({"vendor": vendor})
        if len(conditions) == 1:
            where = conditions[0]
        elif len(conditions) > 1:
            where = {"$and": conditions}

        if collection.count() == 0:
            return []

        result = collection.query(query_texts=[query], n_results=n_results, where=where)

        hits: list[dict] = []
        docs = result.get("documents") or [[]]
        metas = result.get("metadatas") or [[]]
        dists = result.get("distances") or [[]]
        for text, meta, distance in zip(docs[0], metas[0], dists[0]):
            hits.append(
                {
                    "chunk_text": text,
                    "document_id": meta.get("document_id"),
                    "document_type": meta.get("document_type"),
                    "vendor": meta.get("vendor"),
                    "policy_area": meta.get("policy_area"),
                    "source": meta.get("source"),
                    "similarity_distance": distance,
                }
            )
        return hits

    def _run(self, **kwargs) -> dict:
        try:
            parsed = RAGToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        try:
            hits = self.search_knowledge(
                parsed.query, n_results=parsed.n_results, policy_area=parsed.policy_area, vendor=parsed.vendor
            )
            return {"count": len(hits), "results": hits, "evidence_available": len(hits) > 0}
        except Exception as exc:
            return {"error": f"unexpected error: {exc}"}
