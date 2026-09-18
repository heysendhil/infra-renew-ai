"""Deterministic text chunking for the RAG knowledge base (Task 11.2).

Design decision: paragraph-based chunking (split on blank lines),
merging any resulting fragment shorter than `min_chunk_chars` into the
next paragraph, rather than a fixed-size sliding window. The master
file specifies no particular chunking strategy; paragraph boundaries
keep each chunk topically coherent for retrieval, and the process is
fully deterministic - the same document always produces the same
chunks.
"""

from dataclasses import dataclass

DEFAULT_MIN_CHUNK_CHARS = 40


@dataclass(frozen=True)
class Chunk:
    index: int
    text: str


def chunk_text(text: str, *, min_chunk_chars: int = DEFAULT_MIN_CHUNK_CHARS) -> list[Chunk]:
    """Split `text` into paragraph-based chunks, deterministically."""
    raw_paragraphs = [p.strip() for p in text.split("\n\n")]
    raw_paragraphs = [p for p in raw_paragraphs if p]

    merged: list[str] = []
    buffer = ""
    for paragraph in raw_paragraphs:
        buffer = f"{buffer}\n\n{paragraph}".strip() if buffer else paragraph
        if len(buffer) >= min_chunk_chars:
            merged.append(buffer)
            buffer = ""
    if buffer:
        if merged:
            merged[-1] = f"{merged[-1]}\n\n{buffer}"
        else:
            merged.append(buffer)

    return [Chunk(index=i, text=chunk) for i, chunk in enumerate(merged)]
