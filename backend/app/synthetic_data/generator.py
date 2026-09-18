"""Deterministic generation of in-memory synthetic records.

Pure functions only: nothing here touches a database or SQLAlchemy
session. Given the same `seed` integer and the same `reference_date`,
`generate_dataset()` always produces byte-identical output. A
different `seed` varies the *magnitudes* of generated numeric fields
(capacity, cost) within realistic, category-appropriate ranges;
identifiers, dates, and enum states are derived deterministically
from each ScenarioSpec's fixed offsets/values, independent of `seed`,
so natural keys stay stable across regenerations (required for
idempotent seeding - see seed.py).

Every generated record is constructed to already satisfy the Phase 2
database constraints (utilized <= usable <= total, end_date >=
start_date, non-negative financials, 3-character currency,
notice_deadline <= renewal_due_date) - see test_synthetic_data_generator.py.
"""

import random
import zlib
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.db.models.enums import (
    ActiveStatus,
    AssetCategory,
    ContractStatus,
    ContractType,
    Environment,
    LifecycleStatus,
    RenewalStatus,
)
from app.synthetic_data.reference_data import (
    ANNUAL_COST_RANGE_BY_CATEGORY,
    CAPACITY_RANGE_TB_BY_CATEGORY,
    CAPACITY_UNIT,
    CURRENCY,
    PURCHASE_COST_MULTIPLIER_BY_CATEGORY,
    VENDOR_NAMES_BY_ASSET_CATEGORY,
)
from app.synthetic_data.scenarios import ContractScenario, ScenarioSpec

SYNTHETIC_KEY_PREFIX = "SYN"


@dataclass(frozen=True)
class GeneratedRenewal:
    renewal_reference: str
    renewal_due_date: date | None
    notice_deadline: date | None
    current_cost: float | None
    proposed_cost: float | None
    currency: str | None
    status: RenewalStatus


@dataclass(frozen=True)
class GeneratedContract:
    contract_number: str
    name: str
    contract_type: ContractType
    vendor_name: str
    start_date: date | None
    end_date: date | None
    notice_period_days: int | None
    auto_renewal: bool
    status: ContractStatus
    contract_value: float | None
    recurring_cost: float | None
    currency: str | None
    renewals: tuple[GeneratedRenewal, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class GeneratedAsset:
    scenario_key: str
    name: str
    category: AssetCategory
    vendor: str
    model: str | None
    serial_number: str | None
    environment: Environment
    lifecycle_status: LifecycleStatus
    active_status: ActiveStatus
    location: str | None
    capacity_total: float | None
    capacity_unit: str | None
    capacity_usable: float | None
    capacity_utilized: float | None
    support_end_date: date | None
    purchase_cost: float | None
    annual_support_cost: float | None
    currency: str | None
    contracts: tuple[GeneratedContract, ...] = field(default_factory=tuple)


def _natural_key(*parts: str) -> str:
    return "-".join([SYNTHETIC_KEY_PREFIX, *parts]).upper()


def _offset_date(reference_date: date, offset_days: int | None) -> date | None:
    if offset_days is None:
        return None
    return reference_date + timedelta(days=offset_days)


def _pick_vendor(category: AssetCategory, scenario_key: str) -> str:
    """Deterministically pick a vendor for this category, varied by scenario.

    Not RNG-driven: vendor feeds into the Asset's natural-key `name`
    (see seed.py's idempotency lookup), so it must stay identical
    across different `seed` values - only numeric magnitudes should
    vary with `seed`, never identity. Instead of always returning the
    same vendor for a category (which would make every asset in that
    category look identical once the catalog grows), the choice is
    derived from a deterministic hash of the scenario's own stable
    `key` - never Python's salted `hash()`, which varies per process
    and would break reproducibility across runs.
    """
    candidates = VENDOR_NAMES_BY_ASSET_CATEGORY.get(category, ["Generic Vendor"])
    index = zlib.crc32(scenario_key.encode("utf-8")) % len(candidates)
    return candidates[index]


def _generate_capacity(
    category: AssetCategory, utilization_ratio: float | None, rng: random.Random
) -> tuple[float | None, float | None, float | None, str | None]:
    capacity_range = CAPACITY_RANGE_TB_BY_CATEGORY.get(category)
    if capacity_range is None:
        return None, None, None, None

    low, high = capacity_range
    total = round(rng.uniform(low, high), 2)
    usable = round(total * rng.uniform(0.80, 0.95), 2)
    ratio = utilization_ratio if utilization_ratio is not None else rng.uniform(0.20, 0.60)
    utilized = round(usable * ratio, 2)
    return total, usable, utilized, CAPACITY_UNIT


def _generate_costs(category: AssetCategory, rng: random.Random) -> tuple[float | None, float | None]:
    cost_range = ANNUAL_COST_RANGE_BY_CATEGORY.get(category)
    if cost_range is None:
        return None, None

    low, high = cost_range
    annual_cost = round(rng.uniform(low, high), 2)
    multiplier = PURCHASE_COST_MULTIPLIER_BY_CATEGORY.get(category)
    purchase_cost = round(annual_cost * multiplier, 2) if multiplier else None
    return purchase_cost, annual_cost


def _generate_renewal(
    scenario_key: str,
    contract_index: int,
    renewal_index: int,
    renewal_spec,
    reference_date: date,
    annual_cost: float | None,
    rng: random.Random,
) -> GeneratedRenewal:
    current_cost = round(annual_cost * rng.uniform(0.9, 1.0), 2) if annual_cost is not None else None
    proposed_cost = round(annual_cost * rng.uniform(1.0, 1.15), 2) if annual_cost is not None else None

    return GeneratedRenewal(
        renewal_reference=_natural_key(scenario_key, f"c{contract_index}", f"ren{renewal_index}"),
        renewal_due_date=_offset_date(reference_date, renewal_spec.due_offset_days),
        notice_deadline=_offset_date(reference_date, renewal_spec.notice_offset_days),
        current_cost=current_cost,
        proposed_cost=proposed_cost,
        currency=CURRENCY if annual_cost is not None else None,
        status=renewal_spec.status,
    )


def _generate_contract(
    scenario: ScenarioSpec,
    contract_index: int,
    contract_spec: ContractScenario,
    reference_date: date,
    vendor: str,
    annual_cost: float | None,
    rng: random.Random,
) -> GeneratedContract:
    contract_number = _natural_key(scenario.key, f"c{contract_index}")
    renewals = tuple(
        _generate_renewal(scenario.key, contract_index, i, renewal_spec, reference_date, annual_cost, rng)
        for i, renewal_spec in enumerate(contract_spec.renewals)
    )

    return GeneratedContract(
        contract_number=contract_number,
        name=f"{vendor} {contract_spec.contract_type.value.replace('_', ' ').title()} Agreement",
        contract_type=contract_spec.contract_type,
        vendor_name=vendor,
        start_date=_offset_date(reference_date, contract_spec.start_offset_days),
        end_date=_offset_date(reference_date, contract_spec.end_offset_days),
        notice_period_days=contract_spec.notice_period_days,
        auto_renewal=False,
        status=contract_spec.status,
        contract_value=round(annual_cost * 3, 2) if annual_cost is not None else None,
        recurring_cost=annual_cost,
        currency=CURRENCY if annual_cost is not None else None,
        renewals=renewals,
    )


def generate_asset(scenario: ScenarioSpec, *, rng: random.Random, reference_date: date) -> GeneratedAsset:
    """Deterministically generate one Asset (with its Contracts/Renewals) from a ScenarioSpec."""
    vendor = _pick_vendor(scenario.asset_category, scenario.key)
    purchase_cost, annual_cost = (None, None)
    capacity_total = capacity_usable = capacity_utilized = None
    capacity_unit = None
    model = serial_number = location = None

    if scenario.include_optional_fields:
        purchase_cost, annual_cost = _generate_costs(scenario.asset_category, rng)
        capacity_total, capacity_usable, capacity_utilized, capacity_unit = _generate_capacity(
            scenario.asset_category, scenario.utilization_ratio, rng
        )
        model = f"{vendor} {scenario.asset_category.value.replace('_', ' ').title()} Model {rng.randint(100, 999)}"
        serial_number = _natural_key(scenario.key, "sn")
        location = "Synthetic Data Center 1"

    contracts = tuple(
        _generate_contract(scenario, i, contract_spec, reference_date, vendor, annual_cost, rng)
        for i, contract_spec in enumerate(scenario.contracts)
    )

    return GeneratedAsset(
        scenario_key=scenario.key,
        name=f"{vendor} {scenario.asset_category.value.replace('_', ' ').title()} ({scenario.key})",
        category=scenario.asset_category,
        vendor=vendor,
        model=model,
        serial_number=serial_number,
        environment=scenario.environment,
        lifecycle_status=scenario.lifecycle_status,
        active_status=scenario.active_status,
        location=location,
        capacity_total=capacity_total,
        capacity_unit=capacity_unit,
        capacity_usable=capacity_usable,
        capacity_utilized=capacity_utilized,
        support_end_date=_offset_date(reference_date, scenario.support_end_offset_days),
        purchase_cost=purchase_cost,
        annual_support_cost=annual_cost,
        currency=CURRENCY if annual_cost is not None else None,
        contracts=contracts,
    )


def generate_dataset(
    scenarios: tuple[ScenarioSpec, ...],
    *,
    seed: int,
    reference_date: date,
) -> list[GeneratedAsset]:
    """Deterministically generate one GeneratedAsset per scenario, in order.

    The same `(scenarios, seed, reference_date)` always yields the
    same output. A single `random.Random(seed)` is threaded through
    every scenario in catalog order, so the full-dataset output is
    reproducible as a whole, not just per-scenario.
    """
    rng = random.Random(seed)
    return [generate_asset(scenario, rng=rng, reference_date=reference_date) for scenario in scenarios]
