"""Tests for the core Asset ORM model (Task 2.2).

A throwaway in-memory SQLite database is used to exercise the model
against a real database (constraints, uniqueness, enum validation)
without requiring a live PostgreSQL server. The Asset model itself is
designed for PostgreSQL (see app/db/models/asset.py); nothing here
weakens it to make testing easier.

The `db_session` fixture used below comes from tests/conftest.py
(shared across all model tests as of Task 2.3); it provisions all
three tables (Asset/Contract/Renewal), which has no effect on these
Asset-only tests since they never touch Contract or Renewal.
"""

import uuid
from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.db.models import ActiveStatus, Asset, AssetCategory, Environment, LifecycleStatus

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Primary Backup Appliance",
        category=AssetCategory.BACKUP_APPLIANCE,
        vendor="Veeam",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def test_asset_can_be_instantiated_with_valid_data():
    asset = make_asset(
        model="Backup Appliance X1000",
        serial_number="SN-12345",
        description="Primary nightly backup target for the EU datacenter.",
    )

    assert asset.name == "Primary Backup Appliance"
    assert asset.category == AssetCategory.BACKUP_APPLIANCE
    assert asset.vendor == "Veeam"
    assert asset.environment == Environment.PRODUCTION
    assert asset.lifecycle_status == LifecycleStatus.ACTIVE


def test_asset_can_be_persisted_and_retrieved(db_session: Session):
    asset = make_asset(model="Storage Array S200", capacity_total=100, capacity_unit="TB")

    db_session.add(asset)
    db_session.commit()

    fetched = db_session.get(Asset, asset.id)
    assert fetched is not None
    assert fetched.name == "Primary Backup Appliance"
    assert fetched.vendor == "Veeam"
    assert float(fetched.capacity_total) == 100
    assert fetched.capacity_unit == "TB"


def test_primary_key_is_generated_automatically(db_session: Session):
    asset_a = make_asset(name="Asset A")
    asset_b = make_asset(name="Asset B")

    db_session.add_all([asset_a, asset_b])
    db_session.commit()

    assert isinstance(asset_a.id, uuid.UUID)
    assert isinstance(asset_b.id, uuid.UUID)
    assert asset_a.id != asset_b.id


@pytest.mark.parametrize("missing_field", ["name", "vendor", "category", "environment", "lifecycle_status"])
def test_required_fields_are_enforced(db_session: Session, missing_field: str):
    kwargs = dict(
        name="Requires All Fields",
        category=AssetCategory.SAN,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    kwargs[missing_field] = None
    asset = Asset(**kwargs)

    db_session.add(asset)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_enum_fields_accept_valid_values(db_session: Session):
    asset = make_asset(
        category=AssetCategory.CLOUD_STORAGE,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.END_OF_SUPPORT,
        active_status=ActiveStatus.INACTIVE,
    )

    db_session.add(asset)
    db_session.commit()

    fetched = db_session.get(Asset, asset.id)
    assert fetched.category == AssetCategory.CLOUD_STORAGE
    assert fetched.environment == Environment.NON_PRODUCTION
    assert fetched.lifecycle_status == LifecycleStatus.END_OF_SUPPORT
    assert fetched.active_status == ActiveStatus.INACTIVE


def test_invalid_enum_value_is_rejected(db_session: Session):
    asset = make_asset(category="not_a_real_category")

    db_session.add(asset)
    with pytest.raises(StatementError):
        db_session.commit()
    db_session.rollback()


def test_optional_fields_can_be_omitted(db_session: Session):
    asset = make_asset()

    db_session.add(asset)
    db_session.commit()

    fetched = db_session.get(Asset, asset.id)
    assert fetched.description is None
    assert fetched.model is None
    assert fetched.serial_number is None
    assert fetched.location is None
    assert fetched.business_owner is None
    assert fetched.purchase_date is None
    assert fetched.installation_date is None
    assert fetched.support_start_date is None
    assert fetched.support_end_date is None
    assert fetched.capacity_total is None
    assert fetched.capacity_unit is None
    assert fetched.capacity_usable is None
    assert fetched.capacity_utilized is None
    assert fetched.purchase_cost is None
    assert fetched.annual_support_cost is None
    assert fetched.currency is None
    assert fetched.notes is None
    # active_status has a default even though it wasn't set explicitly.
    assert fetched.active_status == ActiveStatus.ACTIVE


def test_timestamps_are_populated_on_create_and_update(db_session: Session):
    asset = make_asset()

    db_session.add(asset)
    db_session.commit()
    db_session.refresh(asset)

    assert asset.created_at is not None
    assert asset.updated_at is not None
    assert asset.updated_at >= asset.created_at

    asset.name = "Renamed Asset"
    db_session.commit()
    db_session.refresh(asset)

    assert asset.updated_at >= asset.created_at


def test_multiple_assets_can_coexist(db_session: Session):
    assets = [
        make_asset(name="Backup Appliance 1", category=AssetCategory.BACKUP_APPLIANCE),
        make_asset(name="Storage Array 1", category=AssetCategory.STORAGE_ARRAY, vendor="Dell EMC"),
        make_asset(name="Cloud Subscription 1", category=AssetCategory.CLOUD_STORAGE, vendor="AWS"),
    ]

    db_session.add_all(assets)
    db_session.commit()

    all_assets = db_session.query(Asset).all()
    assert len(all_assets) == 3
    assert len({a.id for a in all_assets}) == 3


def test_serial_number_uniqueness_is_enforced(db_session: Session):
    db_session.add(make_asset(name="First", serial_number="SN-DUPLICATE"))
    db_session.commit()

    db_session.add(make_asset(name="Second", serial_number="SN-DUPLICATE"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_multiple_assets_may_have_no_serial_number(db_session: Session):
    db_session.add_all(
        [
            make_asset(name="No Serial 1", serial_number=None),
            make_asset(name="No Serial 2", serial_number=None),
        ]
    )
    db_session.commit()

    assert db_session.query(Asset).count() == 2


def test_check_constraint_utilized_capacity_cannot_exceed_usable(db_session: Session):
    asset = make_asset(capacity_usable=50, capacity_utilized=75)

    db_session.add(asset)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_check_constraint_currency_must_be_three_characters(db_session: Session):
    asset = make_asset(currency="US")

    db_session.add(asset)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_lifecycle_and_date_fields_round_trip(db_session: Session):
    asset = make_asset(
        purchase_date=date(2022, 1, 15),
        installation_date=date(2022, 2, 1),
        support_start_date=date(2022, 2, 1),
        support_end_date=date(2026, 2, 1),
        lifecycle_status=LifecycleStatus.END_OF_LIFE,
    )

    db_session.add(asset)
    db_session.commit()

    fetched = db_session.get(Asset, asset.id)
    assert fetched.purchase_date == date(2022, 1, 15)
    assert fetched.support_end_date == date(2026, 2, 1)
    assert fetched.lifecycle_status == LifecycleStatus.END_OF_LIFE
