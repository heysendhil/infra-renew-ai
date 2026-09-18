"""Tests for RAG document ingestion into ChromaDB (Task 11.2).

Uses chromadb.EphemeralClient() (in-memory, no disk persistence) so
tests never touch the real data/chroma/ index, but the embedding
function used is ChromaDB's real default local model (all-MiniLM-L6-v2
via onnxruntime) - genuine embedding/similarity search, not a mock.
"""

import uuid

import chromadb
import pytest

from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR, LoadedDocument, load_knowledge_documents
from app.rag.ingestion import ingest_documents, ingest_knowledge_directory

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



@pytest.fixture
def collection():
    # chromadb.EphemeralClient() instances sharing default settings
    # reuse the same underlying in-process system, so a fixed
    # collection name would leak data between tests - each test gets
    # its own uniquely-named collection instead.
    client = chromadb.EphemeralClient()
    return client.get_or_create_collection(name=f"test_knowledge_{uuid.uuid4().hex}")


def test_ingest_documents_stores_one_entry_per_chunk(collection):
    docs = [
        LoadedDocument(
            document_id="storage/example.md",
            document_type="policy",
            vendor="NetApp",
            policy_area="storage",
            source="knowledge/storage/example.md",
            text="First paragraph is long enough to be its own chunk.\n\nSecond paragraph is also long enough to be its own chunk.",
        )
    ]
    count = ingest_documents(collection, docs)

    assert count == 2
    assert collection.count() == 2


def test_ingest_documents_stores_required_metadata_fields(collection):
    docs = [
        LoadedDocument(
            document_id="storage/example.md",
            document_type="policy",
            vendor="NetApp",
            policy_area="storage",
            source="knowledge/storage/example.md",
            text="A single paragraph long enough to form exactly one chunk of content here.",
        )
    ]
    ingest_documents(collection, docs)

    stored = collection.get(ids=["storage/example.md::chunk-0"])
    metadata = stored["metadatas"][0]

    assert metadata["document_id"] == "storage/example.md"
    assert metadata["document_type"] == "policy"
    assert metadata["vendor"] == "NetApp"
    assert metadata["policy_area"] == "storage"
    assert metadata["source"] == "knowledge/storage/example.md"
    assert metadata["chunk_index"] == 0


def test_ingest_documents_is_idempotent_via_upsert(collection):
    docs = [
        LoadedDocument(
            document_id="storage/example.md",
            document_type="policy",
            vendor="NetApp",
            policy_area="storage",
            source="knowledge/storage/example.md",
            text="A single paragraph long enough to form exactly one chunk of content here.",
        )
    ]
    ingest_documents(collection, docs)
    ingest_documents(collection, docs)

    assert collection.count() == 1


def test_ingest_documents_empty_list_stores_nothing(collection):
    assert ingest_documents(collection, []) == 0
    assert collection.count() == 0


def test_ingest_knowledge_directory_loads_real_knowledge_base(collection):
    count = ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)

    documents = load_knowledge_documents(DEFAULT_KNOWLEDGE_DIR)
    assert count > 0
    assert collection.count() == count
    assert len(documents) >= 14


def test_real_semantic_query_surfaces_both_conflicting_renewal_documents(collection):
    # Live embedding + similarity search (no LLM API key needed) over
    # the deliberately-conflicting renewal-notice-period document pair
    # built for Task 11.5's "conflicting documents" scenario.
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)

    result = collection.query(query_texts=["minimum notice period for contract renewal"], n_results=3)
    document_ids = {meta["document_id"] for meta in result["metadatas"][0]}

    assert "renewal_policies/renewal-approval-policy.md" in document_ids
    assert "renewal_policies/renewal-notice-timing-guide.md" in document_ids
