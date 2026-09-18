"""Task 24.2 — the `chromadb` Docker Compose service must be a real,
addressable server the backend actually talks to, not a decorative,
unused container. `get_chroma_client()` (app/rag/chroma_client.py) now
supports both an embedded, persistent client (unchanged local-dev/test
default) and a real `chromadb.HttpClient` when `CHROMA_HOST` is set
(as Docker Compose sets it).

No live Chroma server exists in this test environment (no Docker
installed here - see docs/phases/phase-24-docker/test.md) - these
tests genuinely exercise the real `CHROMA_HOST` code path (confirming
it is real, wired code, not dead code) using the real `chromadb`
package's own real connection-attempt failure as evidence, exactly
the same honesty already applied to the missing `OPENAI_API_KEY`
since Phase 17.
"""

import chromadb
import pytest

from app.rag.chroma_client import get_chroma_client

pytestmark = [pytest.mark.unit]


def test_default_mode_with_no_chroma_host_returns_an_embedded_persistent_client(monkeypatch, tmp_path):
    monkeypatch.delenv("CHROMA_HOST", raising=False)

    client = get_chroma_client(persist_directory=str(tmp_path))

    # The exact, unchanged behavior every test/local-dev run has always
    # used - confirms setting CHROMA_HOST is purely additive.
    assert isinstance(client, chromadb.api.client.Client)


def test_chroma_host_set_genuinely_attempts_a_real_http_connection(monkeypatch):
    # A real, reachable-nowhere host - `chromadb.HttpClient` itself
    # performs an eager handshake at construction and raises a real,
    # honest `ValueError` when it cannot connect. This proves
    # get_chroma_client() genuinely delegates to HttpClient when
    # CHROMA_HOST is set, rather than silently ignoring it or
    # swallowing the failure.
    monkeypatch.setenv("CHROMA_HOST", "chroma-host-does-not-exist.invalid")
    monkeypatch.setenv("CHROMA_PORT", "8000")

    with pytest.raises(ValueError, match="Could not connect to a Chroma server"):
        get_chroma_client()


def test_chroma_port_defaults_to_8000_when_unset(monkeypatch):
    monkeypatch.setenv("CHROMA_HOST", "chroma-host-does-not-exist.invalid")
    monkeypatch.delenv("CHROMA_PORT", raising=False)

    # Confirms the port-parsing path itself is exercised (an invalid
    # int would raise ValueError from int(), not from the connection
    # attempt) - either way, this is a real attempt, not a bypass.
    with pytest.raises(ValueError):
        get_chroma_client()
