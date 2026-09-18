"""Tests for the Vendor API (Task 18.1) - GET /vendors."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.db.session import get_db
from app.main import app

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.api]



@pytest.fixture()
def client(db_session: Session) -> TestClient:
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Eval Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def test_list_vendors_aggregates_real_asset_data(client: TestClient, db_session: Session):
    db_session.add_all(
        [
            make_asset(name="A1", vendor="NetApp", category=AssetCategory.SAN),
            make_asset(name="A2", vendor="NetApp", category=AssetCategory.NAS),
            make_asset(name="A3", vendor="Dell EMC"),
        ]
    )
    db_session.commit()

    response = client.get("/vendors")

    assert response.status_code == 200
    body = {v["vendor_name"]: v for v in response.json()}
    assert body["NetApp"]["asset_count"] == 2
    assert sorted(body["NetApp"]["asset_categories"]) == ["nas", "san"]
    assert body["Dell EMC"]["asset_count"] == 1
    assert body["NetApp"]["evidence_available"] is True


def test_list_vendors_deterministic_ordering(client: TestClient, db_session: Session):
    db_session.add_all([make_asset(name="A1", vendor="Zeta"), make_asset(name="A2", vendor="Acme")])
    db_session.commit()

    first = [v["vendor_name"] for v in client.get("/vendors").json()]
    assert first == sorted(first)


def test_list_vendors_empty_database_returns_empty_list(client: TestClient, db_session: Session):
    response = client.get("/vendors")
    assert response.status_code == 200
    assert response.json() == []


def test_vendors_endpoint_is_read_only(client: TestClient, db_session: Session):
    assert client.post("/vendors", json={}).status_code == 405
