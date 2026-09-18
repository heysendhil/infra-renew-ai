"""Task 13.3 — Cost evaluation.

Master file (Task 13.3): "Test arithmetic, missing cost, different
currencies, multi-year contracts, expansion and migration cost." Each
of these five named cases gets its own scenario below, against
CostOptimizationTool - fully deterministic, no LLM required.
"""

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.tools.cost_optimization_tool import CostOptimizationTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent, pytest.mark.integration]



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


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def tool(db_session: Session) -> CostOptimizationTool:
    return CostOptimizationTool(session_factory=lambda: db_session)


def test_scenario_arithmetic_renew_current_matches_hand_calculated_total(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=12000, currency="USD")
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id, years=5)

    option = result["options"]["renew_current"]
    assert option["annual_cost"] == 12000
    assert option["total_cost"] == 12000 * 5  # hand-calculated: 60000


def test_scenario_arithmetic_replace_with_support_percent_matches_hand_calculated_total(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.compare_options(
        db_session, asset.id, years=2, replacement_purchase_cost=100000, replacement_support_cost_percent=20
    )

    option = result["options"]["replace"]
    # hand-calculated: 100000 purchase + (100000*0.20)*2 years support = 140000
    assert option["total_cost"] == pytest.approx(140000)


def test_scenario_missing_cost_asset_with_no_contract_at_all(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.compare_options(db_session, asset.id)

    assert result["options"]["renew_current"]["evidence_available"] is False
    assert result["options"]["renew_current"]["total_cost"] is None
    # renew_plus_expansion also depends on renew_current's evidence
    assert result["options"]["renew_plus_expansion"]["evidence_available"] is False


def test_scenario_missing_cost_contract_exists_but_recurring_cost_is_null(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=None)
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id)

    assert result["options"]["renew_current"]["evidence_available"] is False
    assert "reason" in result["options"]["renew_current"]


def test_scenario_different_currencies_reports_contracts_actual_currency(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset(currency="USD")
    contract = make_contract(asset, recurring_cost=5000, currency="EUR")
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id)

    # The contract's own currency is reported, not silently converted
    # or assumed to match the asset's purchase currency - no exchange
    # rate data exists anywhere in this schema.
    assert result["currency"] == "EUR"


def test_scenario_different_currencies_no_contract_falls_back_to_asset_currency(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset(currency="GBP")
    seed(db_session, asset)

    result = tool.compare_options(db_session, asset.id)

    assert result["currency"] == "GBP"


def test_scenario_multi_year_contract_one_year_vs_five_year_horizon(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=8000, currency="USD")
    seed(db_session, contract)

    one_year = tool.compare_options(db_session, asset.id, years=1)
    five_year = tool.compare_options(db_session, asset.id, years=5)

    assert one_year["options"]["renew_current"]["total_cost"] == 8000
    assert five_year["options"]["renew_current"]["total_cost"] == 40000
    assert five_year["comparison_years"] == 5


def test_scenario_multi_year_contract_with_annual_increase_rate_compounds(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id, years=3, annual_increase_rate=0.10)

    # hand-calculated: 10000 + 11000 + 12100 = 33100
    assert result["options"]["renew_current"]["total_cost"] == pytest.approx(33100)


def test_scenario_expansion_cost_requires_assumptions_and_adds_to_renewal(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    without = tool.compare_options(db_session, asset.id, years=3)
    assert without["options"]["renew_plus_expansion"]["evidence_available"] is False

    with_expansion = tool.compare_options(
        db_session, asset.id, years=3, expansion_additional_capacity=20, expansion_cost_per_unit=250
    )
    option = with_expansion["options"]["renew_plus_expansion"]
    assert option["expansion_cost"] == 5000  # 20 * 250
    assert option["total_cost"] == 30000 + 5000


def test_scenario_migration_cost_requires_assumptions_and_combines_one_time_plus_recurring(
    tool: CostOptimizationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)

    without = tool.compare_options(db_session, asset.id)
    assert without["options"]["migration"]["evidence_available"] is False

    with_migration = tool.compare_options(
        db_session, asset.id, years=3, migration_one_time_cost=20000, migration_new_annual_cost=6000
    )
    option = with_migration["options"]["migration"]
    assert option["total_cost"] == 20000 + 6000 * 3  # 38000
