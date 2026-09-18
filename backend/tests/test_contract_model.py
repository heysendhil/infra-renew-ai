"""Tests for the Contract ORM model and its relationship to Asset (Task 2.3)."""

import uuid
from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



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


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="NetApp Support Agreement",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Contract(**defaults)


def test_contract_can_be_instantiated_with_valid_data():
    asset = make_asset()
    contract = make_contract(asset, contract_number="CN-001")

    assert contract.name == "NetApp Support Agreement"
    assert contract.contract_type == ContractType.SUPPORT
    assert contract.vendor_name == "NetApp"
    assert contract.status == ContractStatus.ACTIVE
    assert contract.asset is asset


def test_contract_can_be_persisted_and_retrieved(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_number="CN-002")

    db_session.add(contract)
    db_session.commit()

    fetched = db_session.get(Contract, contract.id)
    assert fetched is not None
    assert fetched.name == "NetApp Support Agreement"
    assert fetched.contract_number == "CN-002"


def test_contract_uuid_is_generated_automatically(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)

    db_session.add(contract)
    db_session.commit()

    assert isinstance(contract.id, uuid.UUID)


def test_contract_correctly_references_asset(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)

    db_session.add(contract)
    db_session.commit()
    db_session.refresh(contract)

    assert contract.asset_id == asset.id
    assert contract.asset.name == asset.name


def test_asset_exposes_its_related_contracts(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_number="CN-003")

    db_session.add(contract)
    db_session.commit()
    db_session.refresh(asset)

    assert len(asset.contracts) == 1
    assert asset.contracts[0].id == contract.id


def test_multiple_contracts_can_belong_to_one_asset(db_session: Session):
    asset = make_asset()
    contract_a = make_contract(asset, contract_number="CN-A", contract_type=ContractType.SUPPORT)
    contract_b = make_contract(asset, contract_number="CN-B", contract_type=ContractType.WARRANTY)

    db_session.add_all([contract_a, contract_b])
    db_session.commit()
    db_session.refresh(asset)

    assert len(asset.contracts) == 2
    assert {c.contract_number for c in asset.contracts} == {"CN-A", "CN-B"}


@pytest.mark.parametrize(
    "contract_type",
    [
        ContractType.MAINTENANCE,
        ContractType.SUPPORT,
        ContractType.WARRANTY,
        ContractType.SOFTWARE_LICENSE,
        ContractType.SUBSCRIPTION,
        ContractType.CLOUD_SUBSCRIPTION,
        ContractType.OTHER,
    ],
)
def test_valid_contract_type_values_work(db_session: Session, contract_type: ContractType):
    asset = make_asset()
    contract = make_contract(asset, contract_type=contract_type)

    db_session.add(contract)
    db_session.commit()

    assert db_session.get(Contract, contract.id).contract_type == contract_type


def test_invalid_contract_type_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_type="not_a_real_type")

    db_session.add(contract)
    with pytest.raises(StatementError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.parametrize(
    "status",
    [
        ContractStatus.DRAFT,
        ContractStatus.ACTIVE,
        ContractStatus.EXPIRING,
        ContractStatus.EXPIRED,
        ContractStatus.CANCELLED,
        ContractStatus.TERMINATED,
    ],
)
def test_valid_contract_status_values_work(db_session: Session, status: ContractStatus):
    asset = make_asset()
    contract = make_contract(asset, status=status)

    db_session.add(contract)
    db_session.commit()

    assert db_session.get(Contract, contract.id).status == status


def test_invalid_contract_status_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, status="not_a_real_status")

    db_session.add(contract)
    with pytest.raises(StatementError):
        db_session.commit()
    db_session.rollback()


def test_end_date_before_start_date_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, start_date=date(2026, 1, 1), end_date=date(2025, 1, 1))

    db_session.add(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_end_date_on_or_after_start_date_is_accepted(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, start_date=date(2025, 1, 1), end_date=date(2026, 1, 1))

    db_session.add(contract)
    db_session.commit()

    assert db_session.get(Contract, contract.id).end_date == date(2026, 1, 1)


def test_negative_contract_value_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_value=-100)

    db_session.add(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_negative_recurring_cost_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=-1)

    db_session.add(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_negative_notice_period_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, notice_period_days=-5)

    db_session.add(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_contract_optional_fields_can_be_omitted(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)

    db_session.add(contract)
    db_session.commit()

    fetched = db_session.get(Contract, contract.id)
    assert fetched.contract_number is None
    assert fetched.vendor_contract_reference is None
    assert fetched.start_date is None
    assert fetched.end_date is None
    assert fetched.renewal_date is None
    assert fetched.notice_period_days is None
    assert fetched.contract_value is None
    assert fetched.recurring_cost is None
    assert fetched.currency is None
    assert fetched.payment_frequency is None
    assert fetched.owner_team is None
    assert fetched.notes is None
    assert fetched.auto_renewal is False  # has a default, even though not set explicitly


def test_contract_timestamps_are_populated(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)

    db_session.add(contract)
    db_session.commit()
    db_session.refresh(contract)

    assert contract.created_at is not None
    assert contract.updated_at is not None
    assert contract.updated_at >= contract.created_at


def test_contract_requires_an_asset(db_session: Session):
    contract = Contract(
        name="Orphan Contract",
        contract_type=ContractType.SUPPORT,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )

    db_session.add(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_contract_with_nonexistent_asset_id_is_rejected(db_session: Session):
    contract = Contract(
        name="Dangling Contract",
        contract_type=ContractType.SUPPORT,
        asset_id=uuid.uuid4(),
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )

    db_session.add(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_contract_number_uniqueness_is_enforced(db_session: Session):
    asset = make_asset()
    db_session.add(make_contract(asset, contract_number="CN-DUP"))
    db_session.commit()

    db_session.add(make_contract(asset, contract_number="CN-DUP"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_deleting_asset_with_contracts_is_restricted(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)

    db_session.add(contract)
    db_session.commit()

    db_session.delete(asset)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
