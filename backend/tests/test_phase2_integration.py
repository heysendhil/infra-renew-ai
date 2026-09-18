"""Phase 2 cross-model validation (Task 2.4).

Task 2.2/2.3 already have exhaustive per-model unit tests. This file
adds the integration-style scenario Task 2.4 specifically asks for -
a realistic Asset -> Contracts -> Renewals graph, persisted once and
then traversed in both directions - plus a couple of targeted
foundation checks (PK uniqueness at volume, cross-model timestamp
consistency) that are only meaningful once all three models exist
together. It intentionally does not re-implement Phase 3's simulated
dataset.
"""

import uuid
from datetime import date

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

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def test_asset_contract_renewal_graph_persists_and_traverses_both_ways(db_session: Session):
    # 1. One realistic Asset.
    asset = Asset(
        name="EU-West Primary Backup Appliance",
        category=AssetCategory.BACKUP_APPLIANCE,
        vendor="Veeam",
        model="Veeam B&R Appliance 3400",
        serial_number="VEE-EUW-0007",
        environment=Environment.PRODUCTION,
        location="Frankfurt DC1",
        business_owner="Infrastructure Team",
        purchase_date=date(2023, 6, 1),
        support_end_date=date(2027, 6, 1),
        lifecycle_status=LifecycleStatus.ACTIVE,
        capacity_total=200,
        capacity_unit="TB",
        capacity_usable=180,
        capacity_utilized=120,
        purchase_cost=85000,
        annual_support_cost=9500,
        currency="USD",
    )

    # 2. Two Contracts belonging to that Asset.
    support_contract = Contract(
        contract_number="CN-SUP-1001",
        name="Veeam Annual Support",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="Veeam",
        start_date=date(2023, 6, 1),
        end_date=date(2026, 6, 1),
        notice_period_days=60,
        auto_renewal=False,
        status=ContractStatus.ACTIVE,
        contract_value=28500,
        recurring_cost=9500,
        currency="USD",
        owner_team="Infrastructure Team",
    )
    license_contract = Contract(
        contract_number="CN-LIC-2002",
        name="Veeam Backup Software License",
        contract_type=ContractType.SOFTWARE_LICENSE,
        asset=asset,
        vendor_name="Veeam",
        start_date=date(2023, 6, 1),
        end_date=date(2025, 6, 1),
        notice_period_days=30,
        auto_renewal=True,
        status=ContractStatus.EXPIRING,
        contract_value=15000,
        currency="USD",
        owner_team="Infrastructure Team",
    )

    # 3. Multiple Renewals belonging to the Contracts.
    support_renewal_past = Renewal(
        renewal_reference="REN-SUP-2024",
        contract=support_contract,
        current_contract_end_date=date(2024, 6, 1),
        renewal_due_date=date(2024, 5, 1),
        notice_deadline=date(2024, 4, 1),
        current_cost=9000,
        proposed_cost=9500,
        currency="USD",
        status=RenewalStatus.RENEWED,
        priority="medium",
    )
    support_renewal_upcoming = Renewal(
        renewal_reference="REN-SUP-2026",
        contract=support_contract,
        current_contract_end_date=date(2026, 6, 1),
        renewal_due_date=date(2026, 5, 1),
        notice_deadline=date(2026, 4, 1),
        current_cost=9500,
        proposed_cost=10200,
        currency="USD",
        status=RenewalStatus.UPCOMING,
        priority="high",
    )
    license_renewal_due = Renewal(
        renewal_reference="REN-LIC-2025",
        contract=license_contract,
        current_contract_end_date=date(2025, 6, 1),
        renewal_due_date=date(2025, 5, 1),
        notice_deadline=date(2025, 4, 1),
        current_cost=15000,
        proposed_cost=16500,
        currency="USD",
        status=RenewalStatus.DUE,
        priority="high",
        recommendation_status="pending_review",
    )

    # 4. Persist everything.
    db_session.add_all(
        [
            asset,
            support_contract,
            license_contract,
            support_renewal_past,
            support_renewal_upcoming,
            license_renewal_due,
        ]
    )
    db_session.commit()

    asset_id = asset.id

    # 5. Retrieve the Asset (fresh query, not the in-memory object).
    db_session.expire_all()
    fetched_asset = db_session.get(Asset, asset_id)
    assert fetched_asset is not None
    assert fetched_asset.name == "EU-West Primary Backup Appliance"

    # 6. Traverse forward: Asset -> Contracts -> Renewals.
    contracts_by_number = {c.contract_number: c for c in fetched_asset.contracts}
    assert set(contracts_by_number) == {"CN-SUP-1001", "CN-LIC-2002"}

    support_renewal_refs = {r.renewal_reference for r in contracts_by_number["CN-SUP-1001"].renewals}
    assert support_renewal_refs == {"REN-SUP-2024", "REN-SUP-2026"}

    license_renewal_refs = {r.renewal_reference for r in contracts_by_number["CN-LIC-2002"].renewals}
    assert license_renewal_refs == {"REN-LIC-2025"}

    # 7. Traverse backward: Renewal -> Contract -> Asset.
    fetched_renewal = (
        db_session.query(Renewal).filter(Renewal.renewal_reference == "REN-LIC-2025").one()
    )
    assert fetched_renewal.contract.contract_number == "CN-LIC-2002"
    assert fetched_renewal.contract.asset.id == asset_id
    assert fetched_renewal.contract.asset.name == "EU-West Primary Backup Appliance"

    # 8. Verify relationships and values are exactly as expected (no cross-contamination).
    assert len(fetched_asset.contracts) == 2
    assert len(contracts_by_number["CN-SUP-1001"].renewals) == 2
    assert len(contracts_by_number["CN-LIC-2002"].renewals) == 1
    assert db_session.query(Asset).count() == 1
    assert db_session.query(Contract).count() == 2
    assert db_session.query(Renewal).count() == 3


def test_primary_keys_are_unique_across_many_records(db_session: Session):
    asset = Asset(
        name="Bulk Test Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="Dell EMC",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    contract = Contract(
        name="Bulk Test Contract",
        contract_type=ContractType.MAINTENANCE,
        asset=asset,
        vendor_name="Dell EMC",
        status=ContractStatus.ACTIVE,
    )
    renewals = [Renewal(contract=contract, status=RenewalStatus.UPCOMING) for _ in range(25)]

    db_session.add_all([asset, contract, *renewals])
    db_session.commit()

    all_ids = (
        [asset.id]
        + [contract.id]
        + [r.id for r in renewals]
    )
    assert all(isinstance(i, uuid.UUID) for i in all_ids)
    assert len(all_ids) == len(set(all_ids))  # no PK collisions


def test_created_and_updated_timestamps_are_consistent_across_all_three_models(db_session: Session):
    asset = Asset(
        name="Timestamp Check Asset",
        category=AssetCategory.NAS,
        vendor="Synology",
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    contract = Contract(
        name="Timestamp Check Contract",
        contract_type=ContractType.WARRANTY,
        asset=asset,
        vendor_name="Synology",
        status=ContractStatus.ACTIVE,
    )
    renewal = Renewal(contract=contract, status=RenewalStatus.UPCOMING)

    db_session.add_all([asset, contract, renewal])
    db_session.commit()
    db_session.refresh(asset)
    db_session.refresh(contract)
    db_session.refresh(renewal)

    for record in (asset, contract, renewal):
        assert record.created_at is not None
        assert record.updated_at is not None
        assert record.updated_at >= record.created_at

    # Mutating an Asset must not touch Contract/Renewal timestamps.
    original_contract_updated_at = contract.updated_at
    original_renewal_updated_at = renewal.updated_at

    asset.notes = "Updated during Task 2.4 validation."
    db_session.commit()
    db_session.refresh(contract)
    db_session.refresh(renewal)

    assert contract.updated_at == original_contract_updated_at
    assert renewal.updated_at == original_renewal_updated_at
