"""Tests for CostOptimizationTool (Task 13.2)."""

import uuid

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.tools.cost_optimization_tool import CostOptimizationTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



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


def test_missing_asset_returns_none(tool: CostOptimizationTool, db_session: Session):
    assert tool.compare_options(db_session, uuid.uuid4()) is None


def test_all_four_options_present(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id)

    assert result["found"] is True
    assert set(result["options"]) == {"renew_current", "renew_plus_expansion", "replace", "migration"}
    assert result["selected_option"] is None  # never auto-selected


def test_renew_current_uses_real_contract_data(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id, years=3)

    option = result["options"]["renew_current"]
    assert option["evidence_available"] is True
    assert option["annual_cost"] == 10000
    assert option["total_cost"] == 30000


def test_renew_current_missing_contract_reports_unavailable(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.compare_options(db_session, asset.id)

    option = result["options"]["renew_current"]
    assert option["evidence_available"] is False
    assert option["total_cost"] is None
    assert "reason" in option


def test_renew_plus_expansion_requires_caller_supplied_assumptions(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    without_assumptions = tool.compare_options(db_session, asset.id)
    assert without_assumptions["options"]["renew_plus_expansion"]["evidence_available"] is False

    with_assumptions = tool.compare_options(
        db_session, asset.id, expansion_additional_capacity=10, expansion_cost_per_unit=500
    )
    option = with_assumptions["options"]["renew_plus_expansion"]
    assert option["evidence_available"] is True
    assert option["expansion_cost"] == 5000
    assert option["total_cost"] == 30000 + 5000
    assert "expansion_additional_capacity=10" in option["assumptions"]


def test_replace_option_requires_purchase_cost_assumption(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    without_cost = tool.compare_options(db_session, asset.id)
    assert without_cost["options"]["replace"]["evidence_available"] is False

    with_cost = tool.compare_options(db_session, asset.id, years=3, replacement_purchase_cost=60000)
    option = with_cost["options"]["replace"]
    assert option["evidence_available"] is True
    assert option["purchase_cost"] == 60000
    assert option["support_total_cost"] == pytest.approx(60000 * 0.18 * 3)
    assert option["total_cost"] == pytest.approx(60000 + 60000 * 0.18 * 3)
    assert any("defaulted" in a for a in option["assumptions"])


def test_replace_option_respects_explicit_support_cost_percent(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.compare_options(
        db_session, asset.id, years=1, replacement_purchase_cost=100000, replacement_support_cost_percent=10
    )
    option = result["options"]["replace"]
    assert option["support_total_cost"] == pytest.approx(10000)
    assert not any("defaulted" in a for a in option["assumptions"])


def test_migration_option_requires_both_assumptions(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    missing_one = tool.compare_options(db_session, asset.id, migration_one_time_cost=15000)
    assert missing_one["options"]["migration"]["evidence_available"] is False

    complete = tool.compare_options(
        db_session, asset.id, years=3, migration_one_time_cost=15000, migration_new_annual_cost=8000
    )
    option = complete["options"]["migration"]
    assert option["evidence_available"] is True
    assert option["total_cost"] == 15000 + 8000 * 3


def test_currency_falls_back_to_asset_when_no_contract(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset(currency="EUR")
    seed(db_session, asset)

    result = tool.compare_options(db_session, asset.id)
    assert result["currency"] == "EUR"


def test_currency_prefers_contract_currency_when_present(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset(currency="EUR")
    contract = make_contract(asset, recurring_cost=1000, currency="USD")
    seed(db_session, contract)

    result = tool.compare_options(db_session, asset.id)
    assert result["currency"] == "USD"


def test_run_dispatches_compare_options(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=5000, currency="USD")
    seed(db_session, contract)

    result = tool._run(asset_id=str(asset.id), years=2)

    assert result["found"] is True
    assert result["comparison_years"] == 2


def test_run_missing_asset_reports_found_false(tool: CostOptimizationTool, db_session: Session):
    missing_id = str(uuid.uuid4())
    result = tool._run(asset_id=missing_id)
    assert result == {"found": False, "asset_id": missing_id}


def test_run_invalid_asset_id_returns_controlled_error(tool: CostOptimizationTool, db_session: Session):
    result = tool._run(asset_id="not-a-uuid")
    assert "error" in result


def test_tool_is_deterministic_for_same_inputs(tool: CostOptimizationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    first = tool.compare_options(db_session, asset.id, years=3, replacement_purchase_cost=60000)
    second = tool.compare_options(db_session, asset.id, years=3, replacement_purchase_cost=60000)

    assert first == second
