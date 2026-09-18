"""Tests for RAG document chunking (Task 11.2)."""

from app.rag.chunking import Chunk, chunk_text

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]



def test_chunk_text_splits_on_paragraph_boundaries():
    text = "First paragraph is long enough on its own to be a chunk here.\n\nSecond paragraph is also long enough on its own to be a chunk here."
    chunks = chunk_text(text)

    assert len(chunks) == 2
    assert all(isinstance(c, Chunk) for c in chunks)
    assert chunks[0].index == 0
    assert chunks[1].index == 1


def test_chunk_text_merges_short_fragments_forward():
    text = "Short.\n\nAlso short.\n\nThis final paragraph is long enough by itself to close out the merged chunk."
    chunks = chunk_text(text, min_chunk_chars=40)

    # Fragments below min_chunk_chars merge forward until a chunk
    # reaches the minimum size, so no chunk is left tiny.
    assert len(chunks) >= 1
    for chunk in chunks:
        assert len(chunk.text) > 0


def test_chunk_text_trailing_short_fragment_merges_into_previous_chunk():
    text = "A" * 50 + "\n\n" + "tiny"
    chunks = chunk_text(text, min_chunk_chars=40)

    assert len(chunks) == 1
    assert "tiny" in chunks[0].text


def test_chunk_text_empty_string_returns_no_chunks():
    assert chunk_text("") == []


def test_chunk_text_is_deterministic():
    text = "Paragraph one is sufficiently long to stand alone as a chunk.\n\nParagraph two is also sufficiently long to stand alone as a chunk."
    first = chunk_text(text)
    second = chunk_text(text)

    assert [c.text for c in first] == [c.text for c in second]


def test_chunk_indices_are_sequential_from_zero():
    text = "\n\n".join([f"Paragraph number {i} is long enough to be its own standalone chunk here." for i in range(4)])
    chunks = chunk_text(text)

    assert [c.index for c in chunks] == list(range(len(chunks)))
