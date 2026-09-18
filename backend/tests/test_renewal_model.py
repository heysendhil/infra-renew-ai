"""Tests for the Renewal ORM model and its relationship to Contract (Task 2.3)."""

import uuid
from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.db.models import (
    Asset,
    AssetCategory,
    Contract,
    ContractStatus,
    ContractType,
    Environment,
    LifecycleStatus,
    Renewal,
    RenewalStatus,
)

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Backup Appliance",
        category=AssetCategory.BACKUP_APPLIANCE,
        vendor="Veeam",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Veeam Support Agreement",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="Veeam",
        status=ContractStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Contract(**defaults)


def make_renewal(contract: Contract, **overrides) -> Renewal:
    defaults = dict(contract=contract, status=RenewalStatus.UPCOMING)
    defaults.update(overrides)
    return Renewal(**defaults)


def test_renewal_can_be_instantiated_with_valid_data():
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, renewal_reference="REN-001")

    assert renewal.status == RenewalStatus.UPCOMING
    assert renewal.contract is contract


def test_renewal_can_be_persisted_and_retrieved(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, renewal_reference="REN-002")

    db_session.add(renewal)
    db_session.commit()

    fetched = db_session.get(Renewal, renewal.id)
    assert fetched is not None
    assert fetched.renewal_reference == "REN-002"


def test_renewal_uuid_is_generated_automatically(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract)

    db_session.add(renewal)
    db_session.commit()

    assert isinstance(renewal.id, uuid.UUID)


def test_renewal_correctly_references_contract(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract)

    db_session.add(renewal)
    db_session.commit()
    db_session.refresh(renewal)

    assert renewal.contract_id == contract.id
    assert renewal.contract.name == contract.name


def test_contract_exposes_its_related_renewals(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, renewal_reference="REN-003")

    db_session.add(renewal)
    db_session.commit()
    db_session.refresh(contract)

    assert len(contract.renewals) == 1
    assert contract.renewals[0].id == renewal.id


def test_multiple_renewals_can_belong_to_one_contract(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal_a = make_renewal(contract, renewal_reference="REN-A", status=RenewalStatus.RENEWED)
    renewal_b = make_renewal(contract, renewal_reference="REN-B", status=RenewalStatus.UPCOMING)

    db_session.add_all([renewal_a, renewal_b])
    db_session.commit()
    db_session.refresh(contract)

    assert len(contract.renewals) == 2
    assert {r.renewal_reference for r in contract.renewals} == {"REN-A", "REN-B"}


@pytest.mark.parametrize(
    "status",
    [
        RenewalStatus.UPCOMING,
        RenewalStatus.DUE,
        RenewalStatus.IN_PROGRESS,
        RenewalStatus.RENEWED,
        RenewalStatus.CANCELLED,
        RenewalStatus.EXPIRED,
    ],
)
def test_valid_renewal_status_values_work(db_session: Session, status: RenewalStatus):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, status=status)

    db_session.add(renewal)
    db_session.commit()

    assert db_session.get(Renewal, renewal.id).status == status


def test_invalid_renewal_status_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, status="not_a_real_status")

    db_session.add(renewal)
    with pytest.raises(StatementError):
        db_session.commit()
    db_session.rollback()


def test_negative_current_cost_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, current_cost=-10)

    db_session.add(renewal)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_negative_proposed_cost_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, proposed_cost=-10)

    db_session.add(renewal)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_notice_deadline_after_due_date_is_rejected(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(
        contract, renewal_due_date=date(2026, 1, 1), notice_deadline=date(2026, 2, 1)
    )

    db_session.add(renewal)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_notice_deadline_on_or_before_due_date_is_accepted(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(
        contract, renewal_due_date=date(2026, 2, 1), notice_deadline=date(2026, 1, 1)
    )

    db_session.add(renewal)
    db_session.commit()

    assert db_session.get(Renewal, renewal.id).notice_deadline == date(2026, 1, 1)


def test_renewal_requires_a_contract(db_session: Session):
    renewal = Renewal(status=RenewalStatus.UPCOMING)

    db_session.add(renewal)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_renewal_with_nonexistent_contract_id_is_rejected(db_session: Session):
    renewal = Renewal(contract_id=uuid.uuid4(), status=RenewalStatus.UPCOMING)

    db_session.add(renewal)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_renewal_optional_fields_can_be_omitted(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract)

    db_session.add(renewal)
    db_session.commit()

    fetched = db_session.get(Renewal, renewal.id)
    assert fetched.renewal_reference is None
    assert fetched.current_contract_end_date is None
    assert fetched.renewal_due_date is None
    assert fetched.notice_deadline is None
    assert fetched.current_cost is None
    assert fetched.proposed_cost is None
    assert fetched.currency is None
    assert fetched.priority is None
    assert fetched.recommendation_status is None
    assert fetched.notes is None


def test_renewal_timestamps_are_populated(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract)

    db_session.add(renewal)
    db_session.commit()
    db_session.refresh(renewal)

    assert renewal.created_at is not None
    assert renewal.updated_at is not None
    assert renewal.updated_at >= renewal.created_at


def test_deleting_contract_with_renewals_is_restricted(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract)

    db_session.add(renewal)
    db_session.commit()

    db_session.delete(contract)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_asset_to_contract_to_renewal_navigation(db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    renewal = make_renewal(contract, renewal_reference="REN-NAV")

    db_session.add(renewal)
    db_session.commit()
    db_session.refresh(asset)

    navigated_renewal = asset.contracts[0].renewals[0]
    assert navigated_renewal.renewal_reference == "REN-NAV"
    assert navigated_renewal.contract.asset.name == asset.name


def test_multiple_assets_contracts_and_renewals_coexist(db_session: Session):
    asset_a = make_asset(name="Asset A")
    asset_b = make_asset(name="Asset B", vendor="Dell EMC")

    contract_a1 = make_contract(asset_a, contract_number="A1")
    contract_a2 = make_contract(asset_a, contract_number="A2")
    contract_b1 = make_contract(asset_b, contract_number="B1")

    renewal_a1 = make_renewal(contract_a1, renewal_reference="R-A1")
    renewal_a2_1 = make_renewal(contract_a2, renewal_reference="R-A2-1")
    renewal_a2_2 = make_renewal(contract_a2, renewal_reference="R-A2-2", status=RenewalStatus.RENEWED)
    renewal_b1 = make_renewal(contract_b1, renewal_reference="R-B1")

    db_session.add_all(
        [asset_a, asset_b, contract_a1, contract_a2, contract_b1, renewal_a1, renewal_a2_1, renewal_a2_2, renewal_b1]
    )
    db_session.commit()

    assert db_session.query(Asset).count() == 2
    assert db_session.query(Contract).count() == 3
    assert db_session.query(Renewal).count() == 4

    db_session.refresh(asset_a)
    db_session.refresh(contract_a2)
    assert len(asset_a.contracts) == 2
    assert len(contract_a2.renewals) == 2
