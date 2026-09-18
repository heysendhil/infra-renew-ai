"""Document ingestion: loading -> chunking -> embedding -> ChromaDB storage (Task 11.2).

Metadata stored per chunk, exactly as the master file specifies:
document_id, document_type, vendor, policy_area, source (plus a
chunk_index needed to keep chunks orderable/addressable, which the
master file does not name but is necessary to implement chunking at
all without losing position information).
"""

from pathlib import Path

from chromadb.api.models.Collection import Collection

from app.rag.chunking import chunk_text
from app.rag.document_loader import LoadedDocument, load_knowledge_documents


def _chunk_id(document_id: str, chunk_index: int) -> str:
    return f"{document_id}::chunk-{chunk_index}"


def ingest_documents(collection: Collection, documents: list[LoadedDocument]) -> int:
    """Chunk and store `documents` in `collection`. Returns the number of chunks stored."""
    ids: list[str] = []
    texts: list[str] = []
    metadatas: list[dict] = []

    for document in documents:
        for chunk in chunk_text(document.text):
            ids.append(_chunk_id(document.document_id, chunk.index))
            texts.append(chunk.text)
            metadatas.append(
                {
                    "document_id": document.document_id,
                    "document_type": document.document_type,
                    "vendor": document.vendor,
                    "policy_area": document.policy_area,
                    "source": document.source,
                    "chunk_index": chunk.index,
                }
            )

    if not ids:
        return 0

    # Upsert (not add) so re-running ingestion against the same
    # documents is idempotent - the same chunk id always overwrites
    # itself rather than duplicating.
    collection.upsert(ids=ids, documents=texts, metadatas=metadatas)
    return len(ids)


def ingest_knowledge_directory(collection: Collection, knowledge_dir: str | Path) -> int:
    """Load every document under `knowledge_dir` and ingest it. Returns the chunk count stored."""
    documents = load_knowledge_documents(knowledge_dir)
    return ingest_documents(collection, documents)
