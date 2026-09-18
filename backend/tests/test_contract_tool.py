"""Tests for ContractTool (Task 7.1)."""

import uuid
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.tools.contract_tool import ContractTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Contract Test Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Support Agreement",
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
def tool(db_session: Session) -> ContractTool:
    return ContractTool(session_factory=lambda: db_session)


# --- get_contract() -------------------------------------------------------------


def test_get_contract_existing(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, name="Findable Contract")
    seed(db_session, contract)

    result = tool.get_contract(db_session, contract.id)

    assert result is not None
    assert result["name"] == "Findable Contract"
    assert result["asset_id"] == str(asset.id)


def test_get_contract_nonexistent_returns_none(tool: ContractTool, db_session: Session):
    assert tool.get_contract(db_session, uuid.uuid4()) is None


def test_get_contract_via_run_not_found(tool: ContractTool):
    result = tool._run(operation="get_contract", contract_id=str(uuid.uuid4()))
    assert result == {"found": False, "contract": None}


# --- search_contracts() ---------------------------------------------------------


def test_search_contracts_by_type_and_status(tool: ContractTool, db_session: Session):
    asset = make_asset()
    seed(
        db_session,
        make_contract(asset, name="Support A", contract_type=ContractType.SUPPORT, status=ContractStatus.ACTIVE),
        make_contract(asset, name="Warranty A", contract_type=ContractType.WARRANTY, status=ContractStatus.ACTIVE),
    )

    result = tool.search_contracts(db_session, contract_type=ContractType.SUPPORT)

    assert len(result) == 1
    assert result[0]["name"] == "Support A"


def test_search_contracts_no_match_returns_empty_list(tool: ContractTool, db_session: Session):
    asset = make_asset()
    seed(db_session, make_contract(asset, contract_type=ContractType.SUPPORT))

    assert tool.search_contracts(db_session, contract_type=ContractType.WARRANTY) == []


def test_search_contracts_by_asset_id(tool: ContractTool, db_session: Session):
    asset_a = make_asset(name="Asset A")
    asset_b = make_asset(name="Asset B", vendor="Dell EMC")
    seed(
        db_session,
        make_contract(asset_a, name="A Contract"),
        make_contract(asset_b, name="B Contract"),
    )

    result = tool.search_contracts(db_session, asset_id=asset_a.id)

    assert len(result) == 1
    assert result[0]["name"] == "A Contract"


# --- get_renewal_date() ----------------------------------------------------------


def test_get_renewal_date_available(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, renewal_date=date(2027, 1, 1))
    seed(db_session, contract)

    result = tool.get_renewal_date(db_session, contract.id)

    assert result["renewal_date"] == "2027-01-01"
    assert result["evidence_available"] is True


def test_get_renewal_date_unavailable_is_reported_not_invented(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, renewal_date=None)
    seed(db_session, contract)

    result = tool.get_renewal_date(db_session, contract.id)

    assert result["renewal_date"] is None
    assert result["evidence_available"] is False


# --- get_notice_period() ---------------------------------------------------------


def test_get_notice_period_available(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, notice_period_days=60)
    seed(db_session, contract)

    result = tool.get_notice_period(db_session, contract.id)

    assert result["notice_period_days"] == 60
    assert result["evidence_available"] is True


def test_get_notice_period_unavailable(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, notice_period_days=None)
    seed(db_session, contract)

    result = tool.get_notice_period(db_session, contract.id)

    assert result["notice_period_days"] is None
    assert result["evidence_available"] is False


# --- get_contract_cost() ---------------------------------------------------------


def test_get_contract_cost_available(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_value=30000, recurring_cost=10000, currency="USD")
    seed(db_session, contract)

    result = tool.get_contract_cost(db_session, contract.id)

    assert result["contract_value"] == 30000.0
    assert result["recurring_cost"] == 10000.0
    assert result["currency"] == "USD"


def test_get_contract_cost_unavailable(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    seed(db_session, contract)

    result = tool.get_contract_cost(db_session, contract.id)

    assert result["contract_value"] is None
    assert result["recurring_cost"] is None


# --- get_auto_renewal_status() ----------------------------------------------------


def test_get_auto_renewal_status_true(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, auto_renewal=True)
    seed(db_session, contract)

    assert tool.get_auto_renewal_status(db_session, contract.id)["auto_renewal"] is True


def test_get_auto_renewal_status_false(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, auto_renewal=False)
    seed(db_session, contract)

    assert tool.get_auto_renewal_status(db_session, contract.id)["auto_renewal"] is False


# --- Error handling / determinism -------------------------------------------------


def test_run_missing_contract_id_returns_controlled_error(tool: ContractTool):
    result = tool._run(operation="get_contract")
    assert "error" in result


def test_run_invalid_contract_id_returns_controlled_error(tool: ContractTool):
    result = tool._run(operation="get_contract", contract_id="not-a-uuid")
    assert "error" in result


def test_repeated_calls_are_deterministic(tool: ContractTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset)
    seed(db_session, contract)

    assert tool.get_contract(db_session, contract.id) == tool.get_contract(db_session, contract.id)


def test_tool_is_a_genuine_crewai_basetool():
    from crewai.tools import BaseTool

    assert issubclass(ContractTool, BaseTool)


def test_tool_has_no_fastapi_or_http_import():
    import app.tools.contract_tool as module

    import_lines = "\n".join(
        line.strip()
        for line in open(module.__file__)
        if line.strip().startswith("import ") or line.strip().startswith("from ")
    ).lower()
    assert "fastapi" not in import_lines
    assert "httpx" not in import_lines
    assert "requests" not in import_lines
