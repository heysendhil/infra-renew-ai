"""Task 3.2 — validation of the complete generated enterprise dataset.

Unlike Task 3.1's smoke tests (2 scenarios), this file seeds the FULL
SCENARIO_CATALOG into the shared in-memory, FK-enforced SQLite test
database and validates the result end-to-end: counts, category/
environment/lifecycle/contract/renewal distributions, orphan/
duplicate checks, and the 12 named business scenarios (A-L). It never
connects to a real PostgreSQL server.
"""

from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, Contract, Renewal
from app.db.models.enums import (
    AssetCategory,
    ContractStatus,
    ContractType,
    Environment,
    LifecycleStatus,
    RenewalStatus,
)
from app.synthetic_data import verification
from app.synthetic_data.generator import generate_dataset
from app.synthetic_data.scenarios import SCENARIO_CATALOG
from app.synthetic_data.seed import seed_database

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]


REFERENCE_DATE = date(2026, 1, 15)

# Target ranges from the Task 3.2 brief.
ASSET_RANGE = range(30, 51)
CONTRACT_RANGE = range(20, 41)
RENEWAL_RANGE = range(20, 51)


@pytest.fixture()
def seeded_session(db_session: Session) -> Session:
    seed_database(db_session, scenarios=SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    return db_session


# --- 1-3: counts within target range ----------------------------------------


def test_asset_count_is_within_target_range(seeded_session: Session):
    count = seeded_session.query(Asset).count()
    assert count in ASSET_RANGE, f"expected 30-50 assets, got {count}"


def test_contract_count_is_within_target_range(seeded_session: Session):
    count = seeded_session.query(Contract).count()
    assert count in CONTRACT_RANGE, f"expected 20-40 contracts, got {count}"


def test_renewal_count_is_within_target_range(seeded_session: Session):
    count = seeded_session.query(Renewal).count()
    assert count in RENEWAL_RANGE, f"expected 20-50 renewals, got {count}"


# --- 4-9: required coverage --------------------------------------------------


def test_all_asset_categories_are_represented(seeded_session: Session):
    represented = set(verification.group_assets_by_category(seeded_session))
    assert represented == set(AssetCategory)


def test_all_required_environments_are_represented(seeded_session: Session):
    represented = set(verification.group_assets_by_environment(seeded_session))
    assert represented == set(Environment)


def test_required_lifecycle_states_are_represented(seeded_session: Session):
    represented = set(verification.group_assets_by_lifecycle_status(seeded_session))
    assert represented == set(LifecycleStatus)


def test_all_contract_types_are_represented(seeded_session: Session):
    represented = set(verification.group_contracts_by_type(seeded_session))
    assert represented == set(ContractType)


def test_all_contract_statuses_are_represented(seeded_session: Session):
    represented = set(verification.group_contracts_by_status(seeded_session))
    assert represented == set(ContractStatus)


def test_all_renewal_statuses_are_represented(seeded_session: Session):
    represented = set(verification.group_renewals_by_status(seeded_session))
    assert represented == set(RenewalStatus)


# --- 10-13: identity / referential integrity ---------------------------------


def test_no_duplicate_synthetic_asset_identities(seeded_session: Session):
    names = [a.name for a in seeded_session.query(Asset).all()]
    assert len(names) == len(set(names))


def test_no_duplicate_contract_identities(seeded_session: Session):
    numbers = [c.contract_number for c in seeded_session.query(Contract).all()]
    assert len(numbers) == len(set(numbers))


def test_no_orphan_contracts(seeded_session: Session):
    asset_ids = {a.id for a in seeded_session.query(Asset).all()}
    for contract in seeded_session.query(Contract).all():
        assert contract.asset_id in asset_ids


def test_no_orphan_renewals(seeded_session: Session):
    contract_ids = {c.id for c in seeded_session.query(Contract).all()}
    for renewal in seeded_session.query(Renewal).all():
        assert renewal.contract_id in contract_ids


# --- 14-17: value validity ----------------------------------------------------


def test_capacity_relationships_are_valid_in_database(seeded_session: Session):
    checked_any = False
    for asset in seeded_session.query(Asset).all():
        if asset.capacity_total is None:
            continue
        checked_any = True
        assert float(asset.capacity_usable) <= float(asset.capacity_total)
        if asset.capacity_utilized is not None:
            assert float(asset.capacity_utilized) <= float(asset.capacity_usable)
    assert checked_any


def test_financial_values_are_valid_in_database(seeded_session: Session):
    for asset in seeded_session.query(Asset).all():
        for value in (asset.purchase_cost, asset.annual_support_cost):
            if value is not None:
                assert float(value) >= 0
    for contract in seeded_session.query(Contract).all():
        for value in (contract.contract_value, contract.recurring_cost):
            if value is not None:
                assert float(value) >= 0
    for renewal in seeded_session.query(Renewal).all():
        for value in (renewal.current_cost, renewal.proposed_cost):
            if value is not None:
                assert float(value) >= 0


def test_contract_dates_are_logically_valid_in_database(seeded_session: Session):
    for contract in seeded_session.query(Contract).all():
        if contract.start_date is not None and contract.end_date is not None:
            assert contract.end_date >= contract.start_date
        # An EXPIRED contract's end date must not be in the future.
        if contract.status == ContractStatus.EXPIRED and contract.end_date is not None:
            assert contract.end_date <= REFERENCE_DATE
        # An ACTIVE contract should not have ended far in the past.
        if contract.status == ContractStatus.ACTIVE and contract.end_date is not None:
            assert contract.end_date >= REFERENCE_DATE


def test_renewal_dates_are_logically_valid_in_database(seeded_session: Session):
    for renewal in seeded_session.query(Renewal).all():
        if renewal.notice_deadline is not None and renewal.renewal_due_date is not None:
            assert renewal.notice_deadline <= renewal.renewal_due_date


# --- 18: business scenarios A-L ----------------------------------------------


def test_scenario_a_urgent_renewal_on_production_asset(seeded_session: Session):
    asset = seeded_session.query(Asset).filter(Asset.name.contains("renewal_due_soon")).one()
    assert asset.environment == Environment.PRODUCTION
    contract = asset.contracts[0]
    assert contract.end_date <= REFERENCE_DATE.replace(year=REFERENCE_DATE.year + 1)
    due_soon = [r for r in contract.renewals if r.renewal_due_date and (r.renewal_due_date - REFERENCE_DATE).days <= 30]
    assert due_soon


def test_scenario_b_high_utilization_production_storage(seeded_session: Session):
    high_util = verification.high_utilization_assets(seeded_session)
    assert any(a.environment == Environment.PRODUCTION for a in high_util)
    assert any(a.category in (AssetCategory.STORAGE_ARRAY, AssetCategory.BACKUP_APPLIANCE) for a in high_util)


def test_scenario_c_underutilized_asset_with_meaningful_cost(seeded_session: Session):
    low_util = verification.low_utilization_assets(seeded_session)
    assert any(a.annual_support_cost is not None and float(a.annual_support_cost) > 0 for a in low_util)


def test_scenario_d_expired_contract_exists(seeded_session: Session):
    expired = seeded_session.query(Contract).filter(Contract.status == ContractStatus.EXPIRED).all()
    assert len(expired) >= 1


def test_scenario_e_asset_with_multiple_contracts(seeded_session: Session):
    assert len(verification.assets_with_multiple_contracts(seeded_session)) >= 1


def test_scenario_f_contract_with_renewal_history(seeded_session: Session):
    assert len(verification.contracts_with_multiple_renewals(seeded_session)) >= 1


def test_scenario_g_cloud_subscription_approaching_renewal(seeded_session: Session):
    cloud_contracts = (
        seeded_session.query(Contract).filter(Contract.contract_type == ContractType.CLOUD_SUBSCRIPTION).all()
    )
    assert any(
        any(r.status in (RenewalStatus.DUE, RenewalStatus.UPCOMING) for r in c.renewals) for c in cloud_contracts
    )


def test_scenario_h_backup_software_license_renewal(seeded_session: Session):
    license_contracts = (
        seeded_session.query(Contract)
        .join(Asset)
        .filter(Contract.contract_type == ContractType.SOFTWARE_LICENSE, Asset.category == AssetCategory.BACKUP_SOFTWARE)
        .all()
    )
    assert len(license_contracts) >= 1


def test_scenario_i_warranty_nearing_expiration(seeded_session: Session):
    warranty_contracts = seeded_session.query(Contract).filter(Contract.contract_type == ContractType.WARRANTY).all()
    assert any(c.status == ContractStatus.EXPIRING for c in warranty_contracts)


def test_scenario_j_lifecycle_risk_end_of_support(seeded_session: Session):
    eos_assets = (
        seeded_session.query(Asset)
        .filter(Asset.lifecycle_status.in_([LifecycleStatus.END_OF_SUPPORT, LifecycleStatus.END_OF_LIFE]))
        .all()
    )
    assert len(eos_assets) >= 1


def test_scenario_k_dr_infrastructure_with_support_info(seeded_session: Session):
    dr_assets = seeded_session.query(Asset).filter(Asset.environment == Environment.DISASTER_RECOVERY).all()
    assert any(len(a.contracts) >= 1 for a in dr_assets)


def test_scenario_l_incomplete_information_record(seeded_session: Session):
    incomplete = seeded_session.query(Asset).filter(Asset.name.contains("incomplete_optional_information")).one()
    assert incomplete.serial_number is None
    assert incomplete.capacity_total is None


# --- 19-21: determinism / idempotency / reset --------------------------------


def test_same_seed_produces_the_same_full_dataset():
    a = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    b = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    assert a == b


def test_reseeding_the_full_dataset_does_not_create_duplicates(db_session: Session):
    first = seed_database(db_session, scenarios=SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    second = seed_database(db_session, scenarios=SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)

    assert first == len(SCENARIO_CATALOG)
    assert second == 0
    assert db_session.query(Asset).count() == len(SCENARIO_CATALOG)


def test_reset_reseed_of_the_full_dataset_works_correctly(db_session: Session):
    seed_database(db_session, scenarios=SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    reinserted = seed_database(
        db_session, scenarios=SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE, reset=True
    )

    assert reinserted == len(SCENARIO_CATALOG)
    assert db_session.query(Asset).count() == len(SCENARIO_CATALOG)


# --- 22: rollback -------------------------------------------------------------


def test_failed_full_dataset_seed_rolls_back_cleanly(db_session: Session, monkeypatch):
    def _boom(*args, **kwargs):
        raise RuntimeError("simulated failure seeding the full catalog")

    # Fail on the last asset so most of the transaction would otherwise commit.
    from app.synthetic_data import seed as seed_module

    original_build_asset = seed_module._build_asset
    call_count = {"n": 0}

    def _fail_near_end(generated):
        call_count["n"] += 1
        if call_count["n"] == len(SCENARIO_CATALOG):
            raise RuntimeError("simulated failure near the end of seeding")
        return original_build_asset(generated)

    monkeypatch.setattr(seed_module, "_build_asset", _fail_near_end)

    with pytest.raises(RuntimeError):
        seed_database(db_session, scenarios=SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)

    assert db_session.query(Asset).count() == 0
    assert db_session.query(Contract).count() == 0
    assert db_session.query(Renewal).count() == 0


# --- Database verification summary (sanity check the helper itself) ---------


def test_summarize_dataset_reports_consistent_totals(seeded_session: Session):
    summary = verification.summarize_dataset(seeded_session)
    assert summary["totals"]["assets"] == seeded_session.query(Asset).count()
    assert summary["totals"]["contracts"] == seeded_session.query(Contract).count()
    assert summary["totals"]["renewals"] == seeded_session.query(Renewal).count()
    assert sum(summary["assets_by_category"].values()) == summary["totals"]["assets"]
    assert sum(summary["assets_by_environment"].values()) == summary["totals"]["assets"]
