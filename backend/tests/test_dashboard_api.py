"""Tests for the Dashboard Summary API (Phase 19, Task 19.1) -
GET /dashboard/summary.

Not one of Task 18.1's originally-named 8 endpoints - a documented,
required-now dependency added in Phase 19 (see
docs/phases/phase-19-nextjs-dashboard/understanding.md).
"""

from datetime import date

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


def test_total_assets_reflects_real_count(client: TestClient, db_session: Session):
    db_session.add_all([make_asset(name="A1"), make_asset(name="A2"), make_asset(name="A3")])
    db_session.commit()

    response = client.get("/dashboard/summary")

    assert response.status_code == 200
    assert response.json()["total_assets"] == 3


def test_upcoming_renewal_counts_correctly_bucketed(client: TestClient, db_session: Session):
    asset = make_asset()
    db_session.add_all(
        [
            make_contract(asset, end_date=date(2026, 1, 15), recurring_cost=1000, currency="USD"),  # 14 days
            make_contract(asset, end_date=date(2026, 2, 15), recurring_cost=2000, currency="USD"),  # 45 days
            make_contract(asset, end_date=date(2026, 3, 15), recurring_cost=3000, currency="USD"),  # 73 days
            make_contract(asset, end_date=date(2027, 6, 1)),  # ~516 days out - beyond the default 120-day window
        ]
    )
    db_session.commit()

    response = client.get("/dashboard/summary", params={"reference_date": "2026-01-01"})
    body = response.json()

    assert body["renewals_within_30_days"] == 1
    assert body["renewals_within_90_days"] == 3
    assert body["upcoming_renewals_count"] == 3  # default within_days=120 excludes the 2027 contract


def test_expired_contracts_excluded_from_upcoming_counts(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2025, 1, 1))
    db_session.add(contract)
    db_session.commit()

    response = client.get("/dashboard/summary", params={"reference_date": "2026-01-01"})
    body = response.json()

    assert body["upcoming_renewals_count"] == 0
    assert body["renewals_within_30_days"] == 0


def test_estimated_renewal_spend_sums_real_recurring_cost_by_currency(
    client: TestClient, db_session: Session
):
    asset = make_asset()
    db_session.add_all(
        [
            make_contract(asset, end_date=date(2026, 2, 1), recurring_cost=10000, currency="USD"),
            make_contract(asset, end_date=date(2026, 2, 1), recurring_cost=5000, currency="USD"),
            make_contract(asset, end_date=date(2026, 2, 1), recurring_cost=2000, currency="EUR"),
        ]
    )
    db_session.commit()

    response = client.get("/dashboard/summary", params={"reference_date": "2026-01-01"})
    body = response.json()

    assert body["estimated_renewal_spend"] == {"USD": 15000.0, "EUR": 2000.0}
    assert body["estimated_renewal_spend_evidence_available"] is True


def test_estimated_renewal_spend_empty_when_no_cost_data(client: TestClient, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 2, 1), recurring_cost=None)
    db_session.add(contract)
    db_session.commit()

    response = client.get("/dashboard/summary", params={"reference_date": "2026-01-01"})
    body = response.json()

    assert body["estimated_renewal_spend"] == {}
    assert body["estimated_renewal_spend_evidence_available"] is False


def test_high_risk_honestly_reported_unavailable_not_fabricated(client: TestClient, db_session: Session):
    response = client.get("/dashboard/summary")
    body = response.json()

    assert body["high_risk_count"] is None
    assert body["high_risk_evidence_available"] is False


def test_dashboard_summary_empty_database(client: TestClient, db_session: Session):
    response = client.get("/dashboard/summary")

    assert response.status_code == 200
    body = response.json()
    assert body["total_assets"] == 0
    assert body["upcoming_renewals_count"] == 0
    assert body["estimated_renewal_spend"] == {}


def test_dashboard_summary_endpoint_is_read_only(client: TestClient, db_session: Session):
    assert client.post("/dashboard/summary", json={}).status_code == 405
