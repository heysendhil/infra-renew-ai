"""Tests for the Contract API (Task 18.1) - GET /contracts."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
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


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Eval Contract",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Contract(**defaults)


def test_list_contracts_returns_seeded_contracts(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, name="Support A", contract_number="C-1")
    db_session.add(contract)
    db_session.commit()

    response = client.get("/contracts")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["name"] == "Support A"
    assert body[0]["contract_number"] == "C-1"
    assert body[0]["asset_id"] == str(asset.id)


def test_list_contracts_deterministic_ordering(client: TestClient, db_session: Session):
    asset = make_asset()
    db_session.add_all(
        [
            make_contract(asset, name="Zebra Contract"),
            make_contract(asset, name="Apple Contract"),
        ]
    )
    db_session.commit()

    first = client.get("/contracts").json()
    second = client.get("/contracts").json()

    names = [c["name"] for c in first]
    assert names == sorted(names)
    assert names == [c["name"] for c in second]


def test_list_contracts_pagination(client: TestClient, db_session: Session):
    asset = make_asset()
    db_session.add_all([make_contract(asset, name=f"Contract {i:02d}") for i in range(5)])
    db_session.commit()

    page1 = client.get("/contracts", params={"limit": 2, "offset": 0}).json()
    page2 = client.get("/contracts", params={"limit": 2, "offset": 2}).json()

    assert [c["name"] for c in page1] == ["Contract 00", "Contract 01"]
    assert [c["name"] for c in page2] == ["Contract 02", "Contract 03"]


def test_list_contracts_invalid_limit_rejected(client: TestClient, db_session: Session):
    assert client.get("/contracts", params={"limit": 0}).status_code == 422
    assert client.get("/contracts", params={"limit": 100_000}).status_code == 422


def test_contracts_endpoint_is_read_only(client: TestClient, db_session: Session):
    assert client.post("/contracts", json={}).status_code == 405
    assert client.delete("/contracts").status_code == 405
