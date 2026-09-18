"""RAG Knowledge Base (Phase 11).

Enterprise Documents -> Document Ingestion -> Text Extraction ->
Chunking -> Embeddings -> ChromaDB -> Retrieval -> RAG Tool -> Agent

See docs/phases/phase-11-rag-knowledge-base/understanding.md for the
documented deviation: ChromaDB's default local embedding function
(no API key required) is used instead of OpenAI embeddings, since no
LLM/embedding API key is configured in this environment. This is a
genuine, live-testable embedding function, not a mock.
"""
