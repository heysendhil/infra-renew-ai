"""Declarative scenario catalog.

A `ScenarioSpec` describes *what kind* of Asset/Contract/Renewal
combination to generate (offsets from the reference date, enum
states, capacity/utilization shape) without containing any concrete
generated values itself - those are produced deterministically by
`generator.py`. `SCENARIO_CATALOG` enumerates the 18 scenarios Task
3.1 requires the structure to be *capable* of representing; it is
data, not a populated dataset - nothing here touches the database.
"""

from dataclasses import dataclass, field

from app.db.models.enums import (
    ActiveStatus,
    AssetCategory,
    ContractStatus,
    ContractType,
    Environment,
    LifecycleStatus,
    RenewalStatus,
)


@dataclass(frozen=True)
class RenewalScenario:
    """One renewal record to generate for a contract."""

    status: RenewalStatus
    due_offset_days: int | None = None
    notice_offset_days: int | None = None


@dataclass(frozen=True)
class ContractScenario:
    """One contract to generate for an asset."""

    contract_type: ContractType
    status: ContractStatus
    start_offset_days: int | None = None
    end_offset_days: int | None = None
    notice_period_days: int | None = None
    renewals: tuple[RenewalScenario, ...] = ()


@dataclass(frozen=True)
class ScenarioSpec:
    """One synthetic Asset (with its Contracts/Renewals) to generate."""

    key: str
    description: str
    asset_category: AssetCategory
    environment: Environment
    lifecycle_status: LifecycleStatus
    active_status: ActiveStatus = ActiveStatus.ACTIVE
    support_end_offset_days: int | None = None
    utilization_ratio: float | None = None  # utilized / usable, when capacity applies
    include_optional_fields: bool = True
    contracts: tuple[ContractScenario, ...] = field(default_factory=tuple)


_ORIGINAL_TASK_3_1_SCENARIOS: tuple[ScenarioSpec, ...] = (
    ScenarioSpec(
        key="healthy_long_support",
        description="Healthy asset with a long remaining support period.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=730,
        utilization_ratio=0.55,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-365,
                end_offset_days=730,
                notice_period_days=60,
                renewals=(RenewalScenario(status=RenewalStatus.UPCOMING, due_offset_days=700, notice_offset_days=640),),
            ),
        ),
    ),
    ScenarioSpec(
        key="approaching_support_expiration",
        description="Asset approaching support expiration.",
        asset_category=AssetCategory.NAS,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=45,
        utilization_ratio=0.6,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.EXPIRING,
                start_offset_days=-320,
                end_offset_days=45,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=30, notice_offset_days=15),),
            ),
        ),
    ),
    ScenarioSpec(
        key="contract_already_expired",
        description="Asset whose contract is already expired.",
        asset_category=AssetCategory.SAN,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=-10,
        utilization_ratio=0.7,
        contracts=(
            ContractScenario(
                contract_type=ContractType.MAINTENANCE,
                status=ContractStatus.EXPIRED,
                start_offset_days=-400,
                end_offset_days=-35,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.EXPIRED, due_offset_days=-35, notice_offset_days=-65),),
            ),
        ),
    ),
    ScenarioSpec(
        key="renewal_due_soon",
        description="Asset with a renewal due soon.",
        asset_category=AssetCategory.BACKUP_APPLIANCE,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=60,
        utilization_ratio=0.5,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.EXPIRING,
                start_offset_days=-300,
                end_offset_days=60,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=15, notice_offset_days=-15),),
            ),
        ),
    ),
    ScenarioSpec(
        key="long_notice_period_approaching_deadline",
        description="Asset with a long notice period and an approaching notice deadline.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=100,
        utilization_ratio=0.65,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-260,
                end_offset_days=100,
                notice_period_days=90,
                renewals=(RenewalScenario(status=RenewalStatus.UPCOMING, due_offset_days=100, notice_offset_days=10),),
            ),
        ),
    ),
    ScenarioSpec(
        key="high_capacity_high_utilization",
        description="High-capacity asset with high utilization.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=400,
        utilization_ratio=0.93,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-200,
                end_offset_days=400,
                notice_period_days=60,
            ),
        ),
    ),
    ScenarioSpec(
        key="low_utilization_cost_candidate",
        description="Asset with low utilization that may be a cost-optimization candidate.",
        asset_category=AssetCategory.NAS,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=300,
        utilization_ratio=0.08,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-100,
                end_offset_days=300,
                notice_period_days=30,
            ),
        ),
    ),
    ScenarioSpec(
        key="multiple_contracts",
        description="Asset with multiple contracts (support + software license).",
        asset_category=AssetCategory.BACKUP_APPLIANCE,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=500,
        utilization_ratio=0.5,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-180,
                end_offset_days=500,
                notice_period_days=60,
            ),
            ContractScenario(
                contract_type=ContractType.SOFTWARE_LICENSE,
                status=ContractStatus.ACTIVE,
                start_offset_days=-180,
                end_offset_days=185,
                notice_period_days=30,
            ),
        ),
    ),
    ScenarioSpec(
        key="contract_with_renewal_history",
        description="Contract with multiple renewal records/history.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=380,
        utilization_ratio=0.6,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-730,
                end_offset_days=380,
                notice_period_days=60,
                renewals=(
                    RenewalScenario(status=RenewalStatus.RENEWED, due_offset_days=-365, notice_offset_days=-425),
                    RenewalScenario(status=RenewalStatus.UPCOMING, due_offset_days=350, notice_offset_days=290),
                ),
            ),
        ),
    ),
    ScenarioSpec(
        key="production_higher_importance",
        description="Production asset with higher business importance (environment-signaled; no risk entity yet).",
        asset_category=AssetCategory.SAN,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=600,
        utilization_ratio=0.7,
        contracts=(
            ContractScenario(
                contract_type=ContractType.MAINTENANCE,
                status=ContractStatus.ACTIVE,
                start_offset_days=-100,
                end_offset_days=600,
                notice_period_days=45,
            ),
        ),
    ),
    ScenarioSpec(
        key="dr_infrastructure",
        description="Disaster-recovery infrastructure.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.DISASTER_RECOVERY,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=500,
        utilization_ratio=0.3,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-150,
                end_offset_days=500,
                notice_period_days=60,
            ),
        ),
    ),
    ScenarioSpec(
        key="non_production_infrastructure",
        description="Non-production infrastructure.",
        asset_category=AssetCategory.NAS,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=250,
        utilization_ratio=0.35,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-90,
                end_offset_days=250,
                notice_period_days=30,
            ),
        ),
    ),
    ScenarioSpec(
        key="cloud_storage_renewal_approaching",
        description="Cloud storage subscription approaching renewal.",
        asset_category=AssetCategory.CLOUD_STORAGE,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=None,
        utilization_ratio=0.75,
        contracts=(
            ContractScenario(
                contract_type=ContractType.CLOUD_SUBSCRIPTION,
                status=ContractStatus.EXPIRING,
                start_offset_days=-345,
                end_offset_days=20,
                notice_period_days=15,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=20, notice_offset_days=5),),
            ),
        ),
    ),
    ScenarioSpec(
        key="backup_software_license_renewal_approaching",
        description="Backup software license approaching renewal.",
        asset_category=AssetCategory.BACKUP_SOFTWARE,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=None,
        utilization_ratio=None,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SOFTWARE_LICENSE,
                status=ContractStatus.EXPIRING,
                start_offset_days=-350,
                end_offset_days=25,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=25, notice_offset_days=-5),),
            ),
        ),
    ),
    ScenarioSpec(
        key="hardware_maintenance_renewal_approaching",
        description="Hardware maintenance contract approaching renewal.",
        asset_category=AssetCategory.SAN,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=40,
        utilization_ratio=0.68,
        contracts=(
            ContractScenario(
                contract_type=ContractType.MAINTENANCE,
                status=ContractStatus.EXPIRING,
                start_offset_days=-325,
                end_offset_days=40,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=40, notice_offset_days=10),),
            ),
        ),
    ),
    ScenarioSpec(
        key="warranty_nearing_expiration",
        description="Warranty nearing expiration.",
        asset_category=AssetCategory.NAS,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=None,
        utilization_ratio=0.4,
        contracts=(
            ContractScenario(
                contract_type=ContractType.WARRANTY,
                status=ContractStatus.EXPIRING,
                start_offset_days=-345,
                end_offset_days=20,
                notice_period_days=None,
            ),
        ),
    ),
    ScenarioSpec(
        key="retired_asset_with_history",
        description="Retired/decommissioned asset with historical contract/renewal information.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.DECOMMISSIONED,
        active_status=ActiveStatus.INACTIVE,
        support_end_offset_days=-400,
        utilization_ratio=None,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.TERMINATED,
                start_offset_days=-1200,
                end_offset_days=-400,
                notice_period_days=60,
                renewals=(RenewalScenario(status=RenewalStatus.EXPIRED, due_offset_days=-400, notice_offset_days=-460),),
            ),
        ),
    ),
    ScenarioSpec(
        key="incomplete_optional_information",
        description="Asset with incomplete/unknown optional information.",
        asset_category=AssetCategory.OTHER_INFRASTRUCTURE,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.PLANNED,
        support_end_offset_days=None,
        utilization_ratio=None,
        include_optional_fields=False,
        contracts=(),
    ),
)


# --- Task 3.2 additions -----------------------------------------------------
#
# Task 3.1 built 18 scenarios covering the required narrative coverage at
# small scale. Task 3.2 needs a ~30-50 asset enterprise-scale dataset with
# full lifecycle/environment/contract-type/contract-status/renewal-status
# coverage. Rather than hand-writing dozens of near-duplicate ScenarioSpec
# literals, this section adds:
#   1. A small number of additional *named* scenarios that close specific
#      coverage gaps the original 18 didn't hit (End of Life/End of Support/
#      Retired lifecycle states, Staging/Development/Test environments,
#      Draft/Cancelled contract status, In Progress/Cancelled renewal
#      status, a 60-90 day renewal window).
#   2. A deterministic *volume* generator that cycles through asset
#      categories and environments to reach realistic dataset scale without
#      dominating any single category - still expressed as ScenarioSpec
#      data through the same generator pipeline, not separate ORM code.

_GAP_FILL_SCENARIOS: tuple[ScenarioSpec, ...] = (
    ScenarioSpec(
        key="end_of_life_asset",
        description="Asset that has reached end of life, with renewal history leading up to it.",
        asset_category=AssetCategory.BACKUP_SOFTWARE,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.END_OF_LIFE,
        support_end_offset_days=-60,
        utilization_ratio=None,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SOFTWARE_LICENSE,
                status=ContractStatus.EXPIRED,
                start_offset_days=-800,
                end_offset_days=-60,
                notice_period_days=30,
                renewals=(
                    RenewalScenario(status=RenewalStatus.RENEWED, due_offset_days=-400, notice_offset_days=-430),
                    RenewalScenario(status=RenewalStatus.EXPIRED, due_offset_days=-60, notice_offset_days=-90),
                ),
            ),
        ),
    ),
    ScenarioSpec(
        key="end_of_support_approaching",
        description="Asset approaching end of support (Scenario J).",
        asset_category=AssetCategory.SAN,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.END_OF_SUPPORT,
        support_end_offset_days=20,
        utilization_ratio=0.62,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.EXPIRING,
                start_offset_days=-345,
                end_offset_days=20,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=20, notice_offset_days=-10),),
            ),
        ),
    ),
    ScenarioSpec(
        key="end_of_support_already",
        description="Asset already at end of support (Scenario J).",
        asset_category=AssetCategory.NAS,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.END_OF_SUPPORT,
        support_end_offset_days=-15,
        utilization_ratio=0.45,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.EXPIRED,
                start_offset_days=-380,
                end_offset_days=-15,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.EXPIRED, due_offset_days=-15, notice_offset_days=-45),),
            ),
        ),
    ),
    ScenarioSpec(
        key="retired_asset_simple",
        description="Retired asset (distinct lifecycle value from decommissioned), simple terminated history.",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.RETIRED,
        active_status=ActiveStatus.INACTIVE,
        support_end_offset_days=-200,
        utilization_ratio=None,
        contracts=(
            ContractScenario(
                contract_type=ContractType.MAINTENANCE,
                status=ContractStatus.TERMINATED,
                start_offset_days=-900,
                end_offset_days=-200,
                notice_period_days=45,
            ),
        ),
    ),
    ScenarioSpec(
        key="staging_environment_asset",
        description="Staging environment coverage.",
        asset_category=AssetCategory.BACKUP_APPLIANCE,
        environment=Environment.STAGING,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=400,
        utilization_ratio=0.35,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-60,
                end_offset_days=400,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.UPCOMING, due_offset_days=400, notice_offset_days=370),),
            ),
        ),
    ),
    ScenarioSpec(
        key="development_environment_asset",
        description="Development environment coverage.",
        asset_category=AssetCategory.NAS,
        environment=Environment.DEVELOPMENT,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=300,
        utilization_ratio=0.2,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.ACTIVE,
                start_offset_days=-40,
                end_offset_days=300,
                notice_period_days=30,
            ),
        ),
    ),
    ScenarioSpec(
        key="test_environment_asset",
        description="Test environment coverage.",
        asset_category=AssetCategory.CLOUD_STORAGE,
        environment=Environment.TEST,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=None,
        utilization_ratio=0.5,
        contracts=(
            ContractScenario(
                contract_type=ContractType.CLOUD_SUBSCRIPTION,
                status=ContractStatus.ACTIVE,
                start_offset_days=-30,
                end_offset_days=335,
                notice_period_days=15,
            ),
        ),
    ),
    ScenarioSpec(
        key="draft_contract_pending",
        description="Newly planned asset with a draft contract still being negotiated (dates legitimately unknown).",
        asset_category=AssetCategory.STORAGE_ARRAY,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.PLANNED,
        support_end_offset_days=None,
        utilization_ratio=None,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUPPORT,
                status=ContractStatus.DRAFT,
                start_offset_days=None,
                end_offset_days=None,
                notice_period_days=None,
            ),
        ),
    ),
    ScenarioSpec(
        key="cancelled_contract_example",
        description="Contract and renewal that were cancelled rather than completed.",
        asset_category=AssetCategory.NAS,
        environment=Environment.NON_PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=250,
        utilization_ratio=0.4,
        contracts=(
            ContractScenario(
                contract_type=ContractType.SUBSCRIPTION,
                status=ContractStatus.CANCELLED,
                start_offset_days=-90,
                end_offset_days=180,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.CANCELLED, due_offset_days=30, notice_offset_days=0),),
            ),
        ),
    ),
    ScenarioSpec(
        key="renewal_in_progress",
        description="Renewal actively being negotiated (Scenario coverage: in-progress renewal).",
        asset_category=AssetCategory.SAN,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=45,
        utilization_ratio=0.58,
        contracts=(
            ContractScenario(
                contract_type=ContractType.OTHER,
                status=ContractStatus.EXPIRING,
                start_offset_days=-320,
                end_offset_days=45,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.IN_PROGRESS, due_offset_days=12, notice_offset_days=-18),),
            ),
        ),
    ),
    ScenarioSpec(
        key="renewal_due_60_to_90_days",
        description="Renewal due within the 60-90 day window.",
        asset_category=AssetCategory.BACKUP_APPLIANCE,
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        support_end_offset_days=75,
        utilization_ratio=0.52,
        contracts=(
            ContractScenario(
                contract_type=ContractType.MAINTENANCE,
                status=ContractStatus.EXPIRING,
                start_offset_days=-290,
                end_offset_days=75,
                notice_period_days=30,
                renewals=(RenewalScenario(status=RenewalStatus.DUE, due_offset_days=75, notice_offset_days=45),),
            ),
        ),
    ),
)


_FILL_CATEGORY_CYCLE: tuple[AssetCategory, ...] = (
    AssetCategory.BACKUP_APPLIANCE,
    AssetCategory.STORAGE_ARRAY,
    AssetCategory.SAN,
    AssetCategory.NAS,
    AssetCategory.BACKUP_SOFTWARE,
    AssetCategory.CLOUD_STORAGE,
    AssetCategory.OTHER_INFRASTRUCTURE,
)

_FILL_ENVIRONMENT_CYCLE: tuple[Environment, ...] = (
    Environment.PRODUCTION,
    Environment.NON_PRODUCTION,
    Environment.PRODUCTION,
    Environment.DISASTER_RECOVERY,
    Environment.STAGING,
    Environment.PRODUCTION,
    Environment.DEVELOPMENT,
    Environment.NON_PRODUCTION,
    Environment.TEST,
    Environment.DISASTER_RECOVERY,
)

_FILL_CONTRACT_TYPE_CYCLE: tuple[ContractType, ...] = (
    ContractType.SUPPORT,
    ContractType.MAINTENANCE,
    ContractType.SUBSCRIPTION,
)

_FILL_UTILIZATION_CYCLE: tuple[float, ...] = (0.30, 0.55, 0.72, 0.88)


def _build_fill_scenarios(count: int) -> tuple[ScenarioSpec, ...]:
    """Deterministically build `count` additional realistic filler scenarios.

    Cycles through asset categories and environments so no single
    category/environment dominates, giving each a straightforward but
    logically-consistent contract (most) and renewal history (many).
    Structure - which category/environment/dates/contract type each
    filler scenario gets - is fixed purely by its index, never by the
    RNG `seed`; only numeric magnitudes (handled downstream by
    generator.py) vary with `seed`, exactly like every hand-authored
    scenario above.
    """
    fill: list[ScenarioSpec] = []
    for i in range(count):
        category = _FILL_CATEGORY_CYCLE[i % len(_FILL_CATEGORY_CYCLE)]
        environment = _FILL_ENVIRONMENT_CYCLE[i % len(_FILL_ENVIRONMENT_CYCLE)]
        contract_type = _FILL_CONTRACT_TYPE_CYCLE[i % len(_FILL_CONTRACT_TYPE_CYCLE)]
        utilization = _FILL_UTILIZATION_CYCLE[i % len(_FILL_UTILIZATION_CYCLE)]
        support_end_offset = 150 + ((i * 37) % 500)
        has_contract = (i % 3) != 2  # ~2/3 of filler assets get a contract; the rest legitimately have none
        has_second_renewal = (i % 4) != 3  # ~3/4 of filler contracts get a short renewal history

        contracts: tuple[ContractScenario, ...] = ()
        if has_contract:
            due_offset = support_end_offset
            renewals = [
                RenewalScenario(
                    status=RenewalStatus.UPCOMING, due_offset_days=due_offset, notice_offset_days=due_offset - 30
                )
            ]
            if has_second_renewal:
                renewals.insert(
                    0,
                    RenewalScenario(
                        status=RenewalStatus.RENEWED,
                        due_offset_days=due_offset - 365,
                        notice_offset_days=due_offset - 395,
                    ),
                )
            contracts = (
                ContractScenario(
                    contract_type=contract_type,
                    status=ContractStatus.ACTIVE,
                    start_offset_days=-200,
                    end_offset_days=due_offset,
                    notice_period_days=45,
                    renewals=tuple(renewals),
                ),
            )

        fill.append(
            ScenarioSpec(
                key=f"fill_{i:02d}_{category.value}_{environment.value}",
                description=(
                    f"Additional realistic {category.value.replace('_', ' ')} asset in "
                    f"{environment.value.replace('_', ' ')} for enterprise-scale dataset coverage."
                ),
                asset_category=category,
                environment=environment,
                lifecycle_status=LifecycleStatus.ACTIVE,
                support_end_offset_days=support_end_offset,
                utilization_ratio=utilization,
                contracts=contracts,
            )
        )
    return tuple(fill)


# Tuned so the full catalog lands within Task 3.2's target ranges
# (~40 assets / ~30 contracts / ~35 renewals) - see
# tests/test_synthetic_data_dataset_quality.py for the exact,
# programmatically-verified counts.
_VOLUME_FILL_COUNT = 11

SCENARIO_CATALOG: tuple[ScenarioSpec, ...] = (
    _ORIGINAL_TASK_3_1_SCENARIOS + _GAP_FILL_SCENARIOS + _build_fill_scenarios(_VOLUME_FILL_COUNT)
)
