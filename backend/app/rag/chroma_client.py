"""ChromaDB client/collection access for the RAG knowledge base.

Design decision: uses ChromaDB's embedded `PersistentClient` (local,
file-based storage) rather than a client/server deployment - no
separate ChromaDB server process is required. This is documented as
a deviation from the `CHROMA_HOST`/`CHROMA_PORT` client/server
configuration implied by Task 1.4's original `.env.example` spec (see
docs/phases/phase-11-rag-knowledge-base/understanding.md); the
embedded mode is self-contained and sufficient for this phase.

Embedding function: ChromaDB's default (`all-MiniLM-L6-v2` via
`onnxruntime`), which runs locally and requires no API key - a
genuine, live embedding function, not a mock. See that same
understanding.md for why this substitutes for OpenAI embeddings.
"""

from pathlib import Path

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection

DEFAULT_PERSIST_DIRECTORY = str(Path(__file__).resolve().parents[3] / "data" / "chroma")
KNOWLEDGE_COLLECTION_NAME = "infrarenew_knowledge"


def get_chroma_client(persist_directory: str | None = None) -> ClientAPI:
    """Return an embedded, persistent ChromaDB client."""
    return chromadb.PersistentClient(path=persist_directory or DEFAULT_PERSIST_DIRECTORY)


def get_knowledge_collection(client: ClientAPI, *, reset: bool = False) -> Collection:
    """Get (or create) the knowledge collection, using ChromaDB's default local embedder."""
    if reset:
        try:
            client.delete_collection(KNOWLEDGE_COLLECTION_NAME)
        except Exception:
            pass  # collection did not exist yet - nothing to reset
    return client.get_or_create_collection(name=KNOWLEDGE_COLLECTION_NAME)
