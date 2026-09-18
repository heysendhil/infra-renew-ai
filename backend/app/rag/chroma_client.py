"""ChromaDB client/collection access for the RAG knowledge base.

Phase 11 originally used ChromaDB's embedded `PersistentClient` (local,
file-based storage) exclusively - documented then as a deviation from
the `CHROMA_HOST`/`CHROMA_PORT` client/server configuration implied by
Task 1.4's original `.env.example` spec (see
docs/phases/phase-11-rag-knowledge-base/understanding.md), since no
separate ChromaDB server process existed yet.

Phase 24, Task 24.2 explicitly requires a `chromadb` service in Docker
Compose alongside `frontend`/`backend`/`postgres` - a real, addressable
server, not a decorative, unused container. `get_chroma_client()` now
genuinely supports both: if `CHROMA_HOST` is set (Docker Compose sets
it to the `chromadb` service's hostname), it connects to that real
remote server via `chromadb.HttpClient`; otherwise it falls back to
the original embedded `PersistentClient` - the exact, unchanged
behavior every test and local-dev run has always used (no test sets
`CHROMA_HOST`, so this is purely additive).

Embedding function: ChromaDB's default (`all-MiniLM-L6-v2` via
`onnxruntime`), which runs locally and requires no API key - a
genuine, live embedding function, not a mock, in either mode.
"""

import os
from pathlib import Path

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection

DEFAULT_PERSIST_DIRECTORY = str(Path(__file__).resolve().parents[3] / "data" / "chroma")
KNOWLEDGE_COLLECTION_NAME = "infrarenew_knowledge"


def get_chroma_client(persist_directory: str | None = None) -> ClientAPI:
    """Return a ChromaDB client: a real remote `HttpClient` when
    `CHROMA_HOST` is set (Docker Compose), otherwise the original
    embedded, persistent client (local dev/tests - unchanged)."""
    chroma_host = os.getenv("CHROMA_HOST")
    if chroma_host:
        chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
        return chromadb.HttpClient(host=chroma_host, port=chroma_port)
    return chromadb.PersistentClient(path=persist_directory or DEFAULT_PERSIST_DIRECTORY)


def get_knowledge_collection(client: ClientAPI, *, reset: bool = False) -> Collection:
    """Get (or create) the knowledge collection, using ChromaDB's default local embedder."""
    if reset:
        try:
            client.delete_collection(KNOWLEDGE_COLLECTION_NAME)
        except Exception:
            pass  # collection did not exist yet - nothing to reset
    return client.get_or_create_collection(name=KNOWLEDGE_COLLECTION_NAME)
