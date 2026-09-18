"""Tests for the Asset Inventory API (Task 4.1).

Reuses the shared `db_session` fixture (tests/conftest.py) - an
in-memory, FK-enforced SQLite database - and wires it into FastAPI's
`get_db` dependency via `app.dependency_overrides`, so the API is
exercised through a real TestClient/HTTP request cycle without ever
touching a live PostgreSQL server.
"""

import uuid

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
        name="Primary Storage Array",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def seed(db_session: Session, *assets: Asset) -> None:
    db_session.add_all(assets)
    db_session.commit()


# --- GET /assets -------------------------------------------------------------


def test_list_assets_returns_seeded_assets(client: TestClient, db_session: Session):
    seed(
        db_session,
        make_asset(name="Asset A", vendor="NetApp"),
        make_asset(name="Asset B", vendor="Dell EMC", category=AssetCategory.SAN),
    )

    response = client.get("/assets")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert {a["name"] for a in body} == {"Asset A", "Asset B"}


def test_list_assets_response_matches_schema_and_is_json_serializable(client: TestClient, db_session: Session):
    seed(
        db_session,
        make_asset(
            name="Schema Check Asset",
            description="A test asset",
            capacity_total=100,
            capacity_unit="TB",
            capacity_usable=90,
            capacity_utilized=50,
            purchase_cost=1000,
            annual_support_cost=200,
            currency="USD",
        ),
    )

    response = client.get("/assets")

    assert response.status_code == 200
    asset = response.json()[0]
    assert isinstance(asset["id"], str)
    uuid.UUID(asset["id"])  # valid UUID string
    assert asset["category"] == "storage_array"
    assert asset["environment"] == "production"
    assert asset["lifecycle_status"] == "active"
    assert asset["capacity_total"] == 100.0
    assert asset["currency"] == "USD"
    assert "created_at" in asset and "updated_at" in asset
    # Optional/nullable fields not set on this asset must still serialize as null, not crash.
    assert asset["model"] is None
    assert asset["serial_number"] is None


def test_list_assets_deterministic_ordering(client: TestClient, db_session: Session):
    seed(
        db_session,
        make_asset(name="Zebra Asset"),
        make_asset(name="Apple Asset"),
        make_asset(name="Mango Asset"),
    )

    first = client.get("/assets").json()
    second = client.get("/assets").json()

    names_first = [a["name"] for a in first]
    assert names_first == sorted(names_first)
    assert names_first == [a["name"] for a in second]


def test_list_assets_pagination_limit_and_offset(client: TestClient, db_session: Session):
    seed(db_session, *[make_asset(name=f"Asset {i:02d}") for i in range(5)])

    page1 = client.get("/assets", params={"limit": 2, "offset": 0}).json()
    page2 = client.get("/assets", params={"limit": 2, "offset": 2}).json()
    page3 = client.get("/assets", params={"limit": 2, "offset": 4}).json()

    assert [a["name"] for a in page1] == ["Asset 00", "Asset 01"]
    assert [a["name"] for a in page2] == ["Asset 02", "Asset 03"]
    assert [a["name"] for a in page3] == ["Asset 04"]


def test_list_assets_invalid_limit_is_rejected(client: TestClient, db_session: Session):
    seed(db_session, make_asset())

    assert client.get("/assets", params={"limit": 0}).status_code == 422
    assert client.get("/assets", params={"limit": -1}).status_code == 422
    assert client.get("/assets", params={"limit": 100_000}).status_code == 422


def test_list_assets_invalid_offset_is_rejected(client: TestClient, db_session: Session):
    seed(db_session, make_asset())

    assert client.get("/assets", params={"offset": -1}).status_code == 422


def test_list_assets_default_limit_is_used_when_omitted(client: TestClient, db_session: Session):
    seed(db_session, make_asset())

    response = client.get("/assets")
    assert response.status_code == 200


# --- GET /assets/{asset_id} ---------------------------------------------------


def test_get_asset_by_id_existing(client: TestClient, db_session: Session):
    asset = make_asset(name="Findable Asset")
    seed(db_session, asset)

    response = client.get(f"/assets/{asset.id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Findable Asset"
    assert response.json()["id"] == str(asset.id)


def test_get_asset_by_id_nonexistent_returns_404(client: TestClient, db_session: Session):
    response = client.get(f"/assets/{uuid.uuid4()}")

    assert response.status_code == 404


def test_get_asset_by_id_invalid_uuid_returns_422(client: TestClient, db_session: Session):
    response = client.get("/assets/not-a-uuid")

    assert response.status_code == 422


# --- GET /assets/vendor/{vendor} ---------------------------------------------


def test_list_assets_by_vendor_matches(client: TestClient, db_session: Session):
    seed(
        db_session,
        make_asset(name="Veeam Asset", vendor="Veeam"),
        make_asset(name="NetApp Asset", vendor="NetApp"),
    )

    response = client.get("/assets/vendor/Veeam")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["vendor"] == "Veeam"


def test_list_assets_by_vendor_no_matches_returns_empty_list(client: TestClient, db_session: Session):
    seed(db_session, make_asset(vendor="NetApp"))

    response = client.get("/assets/vendor/DoesNotExist")

    assert response.status_code == 200
    assert response.json() == []


# --- GET /assets/type/{asset_type} -------------------------------------------


def test_list_assets_by_type_matches(client: TestClient, db_session: Session):
    seed(
        db_session,
        make_asset(name="SAN Asset", category=AssetCategory.SAN),
        make_asset(name="NAS Asset", category=AssetCategory.NAS),
    )

    response = client.get("/assets/type/san")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["category"] == "san"


def test_list_assets_by_type_no_matches_returns_empty_list(client: TestClient, db_session: Session):
    seed(db_session, make_asset(category=AssetCategory.SAN))

    response = client.get("/assets/type/nas")

    assert response.status_code == 200
    assert response.json() == []


def test_list_assets_by_invalid_type_returns_empty_list_not_error(client: TestClient, db_session: Session):
    seed(db_session, make_asset(category=AssetCategory.SAN))

    response = client.get("/assets/type/not_a_real_category")

    assert response.status_code == 200
    assert response.json() == []


# --- Read-only confirmation ---------------------------------------------------


def test_assets_endpoints_are_read_only(client: TestClient, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    assert client.post("/assets", json={}).status_code == 405
    assert client.put(f"/assets/{asset.id}", json={}).status_code == 405
    assert client.patch(f"/assets/{asset.id}", json={}).status_code == 405
    assert client.delete(f"/assets/{asset.id}").status_code == 405


def test_openapi_schema_registers_no_write_operations_on_assets():
    schema = app.openapi()
    for path, operations in schema["paths"].items():
        if path.startswith("/assets"):
            assert set(operations.keys()) <= {"get"}, f"unexpected write method on {path}: {operations.keys()}"
