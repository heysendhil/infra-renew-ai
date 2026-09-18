"""Tests for the synthetic data generator (Task 3.1).

Pure generation tests only - no database involved. Database-facing
seed behavior is covered separately in test_synthetic_data_seed.py.
"""

from datetime import date

from app.db.models.enums import (
    ActiveStatus,
    AssetCategory,
    ContractStatus,
    ContractType,
    Environment,
    LifecycleStatus,
    RenewalStatus,
)
from app.synthetic_data.generator import generate_dataset
from app.synthetic_data.scenarios import SCENARIO_CATALOG

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]


REFERENCE_DATE = date(2026, 1, 15)


def test_generation_is_deterministic_for_the_same_seed():
    dataset_a = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    dataset_b = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)

    assert len(dataset_a) == len(dataset_b) == len(SCENARIO_CATALOG)
    for a, b in zip(dataset_a, dataset_b):
        assert a == b


def test_different_seeds_vary_generated_numeric_magnitudes():
    dataset_a = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    dataset_b = generate_dataset(SCENARIO_CATALOG, seed=2, reference_date=REFERENCE_DATE)

    capacities_a = [a.capacity_total for a in dataset_a if a.capacity_total is not None]
    capacities_b = [b.capacity_total for b in dataset_b if b.capacity_total is not None]
    assert capacities_a != capacities_b


def test_different_seeds_do_not_change_identifiers_dates_or_enum_state():
    dataset_a = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    dataset_b = generate_dataset(SCENARIO_CATALOG, seed=999, reference_date=REFERENCE_DATE)

    for a, b in zip(dataset_a, dataset_b):
        assert a.name == b.name
        assert a.category == b.category
        assert a.environment == b.environment
        assert a.lifecycle_status == b.lifecycle_status
        assert a.support_end_date == b.support_end_date
        for ca, cb in zip(a.contracts, b.contracts):
            assert ca.contract_number == cb.contract_number
            assert ca.start_date == cb.start_date
            assert ca.end_date == cb.end_date
            assert ca.status == cb.status
            for ra, rb in zip(ca.renewals, cb.renewals):
                assert ra.renewal_reference == rb.renewal_reference
                assert ra.renewal_due_date == rb.renewal_due_date
                assert ra.status == rb.status


def test_generated_asset_names_are_unique():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    names = [a.name for a in dataset]
    assert len(names) == len(set(names))


def test_generated_contract_numbers_are_unique():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    contract_numbers = [c.contract_number for a in dataset for c in a.contracts]
    assert len(contract_numbers) == len(set(contract_numbers))


def test_generated_renewal_references_are_unique():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    renewal_refs = [r.renewal_reference for a in dataset for c in a.contracts for r in c.renewals]
    assert len(renewal_refs) == len(set(renewal_refs))


def test_asset_to_contract_references_resolve_by_construction():
    # There is no FK at this layer (plain dataclasses), but every
    # GeneratedContract is only ever reachable via its owning
    # GeneratedAsset.contracts tuple - there is no way to construct
    # an orphaned contract with this generator's API.
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    scenario_with_contracts = next(a for a in dataset if a.contracts)
    assert all(c.vendor_name for c in scenario_with_contracts.contracts)


def test_contract_to_renewal_references_resolve_by_construction():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    contract_with_renewals = next(c for a in dataset for c in a.contracts if c.renewals)
    assert all(r.status in RenewalStatus for r in contract_with_renewals.renewals)


def test_generated_capacity_relationships_are_valid():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    checked_any = False
    for asset in dataset:
        if asset.capacity_total is None:
            continue
        checked_any = True
        assert asset.capacity_total >= 0
        assert asset.capacity_usable is not None
        assert asset.capacity_usable <= asset.capacity_total
        if asset.capacity_utilized is not None:
            assert asset.capacity_utilized >= 0
            assert asset.capacity_utilized <= asset.capacity_usable
    assert checked_any, "expected at least one scenario with capacity data"


def test_generated_dates_are_logically_valid():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    for asset in dataset:
        for contract in asset.contracts:
            if contract.start_date is not None and contract.end_date is not None:
                assert contract.end_date >= contract.start_date
            for renewal in contract.renewals:
                if renewal.notice_deadline is not None and renewal.renewal_due_date is not None:
                    assert renewal.notice_deadline <= renewal.renewal_due_date


def test_generated_financial_values_are_non_negative():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    for asset in dataset:
        for value in (asset.purchase_cost, asset.annual_support_cost):
            if value is not None:
                assert value >= 0
        for contract in asset.contracts:
            for value in (contract.contract_value, contract.recurring_cost):
                if value is not None:
                    assert value >= 0
            if contract.notice_period_days is not None:
                assert contract.notice_period_days >= 0
            for renewal in contract.renewals:
                for value in (renewal.current_cost, renewal.proposed_cost):
                    if value is not None:
                        assert value >= 0


def test_generated_currencies_are_three_characters():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    for asset in dataset:
        if asset.currency is not None:
            assert len(asset.currency) == 3
        for contract in asset.contracts:
            if contract.currency is not None:
                assert len(contract.currency) == 3
            for renewal in contract.renewals:
                if renewal.currency is not None:
                    assert len(renewal.currency) == 3


def test_generated_enum_values_belong_to_the_approved_enums():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    for asset in dataset:
        assert isinstance(asset.category, AssetCategory)
        assert isinstance(asset.environment, Environment)
        assert isinstance(asset.lifecycle_status, LifecycleStatus)
        assert isinstance(asset.active_status, ActiveStatus)
        for contract in asset.contracts:
            assert isinstance(contract.contract_type, ContractType)
            assert isinstance(contract.status, ContractStatus)
            for renewal in contract.renewals:
                assert isinstance(renewal.status, RenewalStatus)


ORIGINAL_TASK_3_1_SCENARIO_KEYS = {
    "healthy_long_support",
    "approaching_support_expiration",
    "contract_already_expired",
    "renewal_due_soon",
    "long_notice_period_approaching_deadline",
    "high_capacity_high_utilization",
    "low_utilization_cost_candidate",
    "multiple_contracts",
    "contract_with_renewal_history",
    "production_higher_importance",
    "dr_infrastructure",
    "non_production_infrastructure",
    "cloud_storage_renewal_approaching",
    "backup_software_license_renewal_approaching",
    "hardware_maintenance_renewal_approaching",
    "warranty_nearing_expiration",
    "retired_asset_with_history",
    "incomplete_optional_information",
}


def test_catalog_still_contains_the_original_eighteen_task_3_1_scenarios():
    # Task 3.2 extends the catalog (more scenarios + volume filler) but
    # must not remove or rename anything Task 3.1 already established.
    catalog_keys = {s.key for s in SCENARIO_CATALOG}
    assert ORIGINAL_TASK_3_1_SCENARIO_KEYS.issubset(catalog_keys)


def test_catalog_has_no_duplicate_scenario_keys():
    keys = [s.key for s in SCENARIO_CATALOG]
    assert len(keys) == len(set(keys))


def test_catalog_expanded_for_task_3_2_enterprise_scale_coverage():
    # Task 3.2 targets ~40 assets; the catalog (1 asset per scenario)
    # must have grown well beyond Task 3.1's original 18.
    assert len(SCENARIO_CATALOG) > 18


def test_incomplete_information_scenario_omits_optional_fields():
    dataset = generate_dataset(SCENARIO_CATALOG, seed=1, reference_date=REFERENCE_DATE)
    incomplete = next(a for a in dataset if a.scenario_key == "incomplete_optional_information")

    assert incomplete.model is None
    assert incomplete.serial_number is None
    assert incomplete.location is None
    assert incomplete.capacity_total is None
    assert incomplete.purchase_cost is None
    # Required fields are still always populated, even here.
    assert incomplete.name
    assert incomplete.category is not None
    assert incomplete.environment is not None
