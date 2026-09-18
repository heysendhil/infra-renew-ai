"""Tests for VendorCommunicationTool (Task 15.1)."""

import uuid
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.tools.vendor_communication_tool import DRAFT_STATUS, MESSAGE_TYPES, VendorCommunicationTool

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
def tool(db_session: Session) -> VendorCommunicationTool:
    return VendorCommunicationTool(session_factory=lambda: db_session)


def test_missing_asset_returns_none(tool: VendorCommunicationTool, db_session: Session):
    assert tool.draft_message(db_session, uuid.uuid4(), "upgrade_inquiry") is None


@pytest.mark.parametrize("message_type", MESSAGE_TYPES)
def test_every_message_type_marked_draft(tool: VendorCommunicationTool, db_session: Session, message_type):
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    result = tool.draft_message(db_session, asset.id, message_type)

    assert result["status"] == DRAFT_STATUS == "DRAFT — HUMAN REVIEW REQUIRED"


def test_renewal_pricing_request_uses_real_contract_data(tool: VendorCommunicationTool, db_session: Session):
    asset = make_asset(vendor="NetApp")
    contract = make_contract(
        asset, contract_number="C-42", end_date=date(2026, 6, 1), recurring_cost=12000, currency="USD"
    )
    seed(db_session, contract)

    result = tool.draft_message(db_session, asset.id, "renewal_pricing_request")

    assert result["evidence_available"] is True
    assert "C-42" in result["body"]
    assert "2026-06-01" in result["body"]
    assert "12000" in result["body"]
    assert "NetApp" in result["body"]


def test_renewal_pricing_request_missing_contract_reports_unavailable(
    tool: VendorCommunicationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.draft_message(db_session, asset.id, "renewal_pricing_request")

    assert result["evidence_available"] is False
    assert "no active contract" in result["body"].lower()


def test_support_renewal_request_missing_contract_reports_unavailable(
    tool: VendorCommunicationTool, db_session: Session
):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.draft_message(db_session, asset.id, "support_renewal_request")

    assert result["evidence_available"] is False


def test_capacity_expansion_request_never_states_specific_price_without_data(
    tool: VendorCommunicationTool, db_session: Session
):
    asset = make_asset(capacity_total=None, capacity_usable=None, capacity_utilized=None)
    seed(db_session, asset)

    result = tool.draft_message(db_session, asset.id, "capacity_expansion_request")

    assert result["evidence_used"]["capacity_data"] is False
    assert "do not have current capacity figures" in result["body"].lower()


def test_capacity_expansion_request_cites_real_capacity_when_present(
    tool: VendorCommunicationTool, db_session: Session
):
    asset = make_asset(capacity_total=500, capacity_unit="TB")
    seed(db_session, asset)

    result = tool.draft_message(db_session, asset.id, "capacity_expansion_request")

    assert "500" in result["body"]
    assert "TB" in result["body"]


def test_upgrade_inquiry_never_invents_upgrade_options(tool: VendorCommunicationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.draft_message(db_session, asset.id, "upgrade_inquiry")

    assert result["evidence_used"]["upgrade_path_data"] is False
    assert "do not have upgrade-path information" in result["body"].lower()


def test_no_draft_ever_contains_an_order_or_commitment_claim(tool: VendorCommunicationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    for message_type in MESSAGE_TYPES:
        result = tool.draft_message(db_session, asset.id, message_type)
        assert "does not constitute an order" in result["body"].lower() or "not requesting a quote" in result["body"].lower()


def test_run_dispatches_draft_message(tool: VendorCommunicationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool._run(asset_id=str(asset.id), message_type="upgrade_inquiry")

    assert result["found"] is True
    assert result["status"] == DRAFT_STATUS


def test_run_missing_asset_reports_found_false(tool: VendorCommunicationTool, db_session: Session):
    missing_id = str(uuid.uuid4())
    result = tool._run(asset_id=missing_id, message_type="upgrade_inquiry")
    assert result == {"found": False, "asset_id": missing_id}


def test_run_invalid_asset_id_returns_controlled_error(tool: VendorCommunicationTool, db_session: Session):
    result = tool._run(asset_id="not-a-uuid", message_type="upgrade_inquiry")
    assert "error" in result


def test_run_invalid_message_type_returns_controlled_error(tool: VendorCommunicationTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)
    result = tool._run(asset_id=str(asset.id), message_type="not_a_real_type")
    assert "error" in result


def test_tool_has_no_smtp_or_http_import():
    # Structural guarantee: this Tool cannot send anything because it
    # imports no transport mechanism at all - a deterministic, static
    # confirmation the DRAFT marker's guarantee is real, not just
    # documented.
    import inspect

    import app.tools.vendor_communication_tool as module

    source = inspect.getsource(module)
    import_lines = [line for line in source.splitlines() if line.strip().startswith(("import ", "from "))]
    for line in import_lines:
        assert "smtp" not in line.lower()
        assert "requests" not in line.lower()
        assert "httpx" not in line.lower()


def test_tool_is_deterministic_for_same_inputs(tool: VendorCommunicationTool, db_session: Session):
    asset = make_asset()
    contract = make_contract(asset, contract_number="C-1", end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    first = tool.draft_message(db_session, asset.id, "renewal_pricing_request")
    second = tool.draft_message(db_session, asset.id, "renewal_pricing_request")

    assert first == second
