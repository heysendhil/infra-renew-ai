"""Static guards for docker-compose.yml, added after Phase 29's live
persistence validation found a real defect: the `chromadb/chroma` image
persists to `/data`, but the named volume was mounted at the older
`/chroma/chroma` path, so ChromaDB data was lost whenever the container
was recreated (it survived only a plain `docker compose restart`, which
is how Phase 24's own persistence check missed it).
"""

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.unit

COMPOSE_FILE = Path(__file__).resolve().parents[2] / "docker-compose.yml"
CHROMA_PERSIST_PATH = "/data"  # `persist_path` in the chromadb/chroma image's /config.yaml


@pytest.fixture(scope="module")
def compose() -> dict:
    return yaml.safe_load(COMPOSE_FILE.read_text())


def test_chroma_named_volume_is_mounted_at_the_images_persist_path(compose):
    assert f"chroma_data:{CHROMA_PERSIST_PATH}" in compose["services"]["chromadb"]["volumes"]


def test_postgres_named_volume_is_mounted_at_its_data_directory(compose):
    assert "postgres_data:/var/lib/postgresql/data" in compose["services"]["postgres"]["volumes"]


def test_both_persistent_volumes_are_declared(compose):
    assert {"postgres_data", "chroma_data"} <= set(compose["volumes"])
