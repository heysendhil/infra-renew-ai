"""Tests for VendorTool (Task 10.1).

See vendor_tool.py's module docstring for which capabilities are
fully real (get_vendor, get_eos), partially real (get_eol), and
always evidence-unavailable (get_vendor_lifecycle's dataset limits,
get_upgrade_options) given the actual schema.
"""

import uuid
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.tools.vendor_tool import VendorTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Vendor Test Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def tool(db_session: Session) -> VendorTool:
    return VendorTool(session_factory=lambda: db_session)


# --- get_vendor() ------------------------------------------------------------------


def test_get_vendor_aggregates_real_assets(tool: VendorTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="A1", vendor="NetApp", category=AssetCategory.STORAGE_ARRAY),
        make_asset(name="A2", vendor="NetApp", category=AssetCategory.NAS),
        make_asset(name="B1", vendor="Dell EMC"),
    )

    result = tool.get_vendor(db_session, "NetApp")

    assert result["asset_count"] == 2
    assert result["evidence_available"] is True
    assert set(result["asset_categories"]) == {"storage_array", "nas"}


def test_get_vendor_unknown_vendor_reports_no_evidence(tool: VendorTool, db_session: Session):
    seed(db_session, make_asset(vendor="NetApp"))

    result = tool.get_vendor(db_session, "Totally Unknown Vendor")

    assert result["asset_count"] == 0
    assert result["evidence_available"] is False


# --- get_vendor_lifecycle() ---------------------------------------------------------


def test_get_vendor_lifecycle_breakdown(tool: VendorTool, db_session: Session):
    seed(
        db_session,
        make_asset(vendor="Veeam", lifecycle_status=LifecycleStatus.ACTIVE),
        make_asset(vendor="Veeam", lifecycle_status=LifecycleStatus.ACTIVE),
        make_asset(vendor="Veeam", lifecycle_status=LifecycleStatus.END_OF_SUPPORT),
    )

    result = tool.get_vendor_lifecycle(db_session, "Veeam")

    assert result["lifecycle_status_breakdown"] == {"active": 2, "end_of_support": 1}
    assert result["evidence_available"] is True


def test_get_vendor_lifecycle_unknown_vendor(tool: VendorTool, db_session: Session):
    result = tool.get_vendor_lifecycle(db_session, "Nonexistent")
    assert result["evidence_available"] is False


# --- get_eol() -----------------------------------------------------------------------


def test_get_eol_true_for_end_of_life_asset(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_LIFE)
    seed(db_session, asset)

    result = tool.get_eol(db_session, asset.id)

    assert result["is_end_of_life"] is True
    # No eol_date field exists anywhere in the schema - always unavailable.
    assert result["eol_date"] is None
    assert result["eol_date_evidence_available"] is False


def test_get_eol_false_for_active_asset(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.ACTIVE)
    seed(db_session, asset)

    result = tool.get_eol(db_session, asset.id)

    assert result["is_end_of_life"] is False


def test_get_eol_missing_asset(tool: VendorTool, db_session: Session):
    assert tool.get_eol(db_session, uuid.uuid4()) is None


# --- get_eos() -----------------------------------------------------------------------


def test_get_eos_with_real_support_end_date(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_SUPPORT, support_end_date=date(2025, 6, 1))
    seed(db_session, asset)

    result = tool.get_eos(db_session, asset.id)

    assert result["is_end_of_support"] is True
    assert result["support_end_date"] == "2025-06-01"
    assert result["evidence_available"] is True


def test_get_eos_missing_support_end_date(tool: VendorTool, db_session: Session):
    asset = make_asset(support_end_date=None)
    seed(db_session, asset)

    result = tool.get_eos(db_session, asset.id)

    assert result["evidence_available"] is False
    assert result["support_end_date"] is None


# --- get_upgrade_options() ------------------------------------------------------------


def test_get_upgrade_options_always_unavailable(tool: VendorTool, db_session: Session):
    asset = make_asset()
    seed(db_session, asset)

    result = tool.get_upgrade_options(db_session, asset.id)

    assert result["evidence_available"] is False
    assert result["upgrade_options"] == []
    assert "no upgrade-path data" in result["reason"].lower()


def test_get_upgrade_options_missing_asset(tool: VendorTool, db_session: Session):
    assert tool.get_upgrade_options(db_session, uuid.uuid4()) is None


# --- _run() dispatch / errors ----------------------------------------------------------


def test_run_get_vendor(tool: VendorTool, db_session: Session):
    seed(db_session, make_asset(vendor="NetApp"))

    result = tool._run(operation="get_vendor", vendor_name="NetApp")

    assert result["asset_count"] == 1


def test_run_missing_vendor_name_is_controlled_error(tool: VendorTool):
    result = tool._run(operation="get_vendor")
    assert "error" in result


def test_run_get_eol_missing_asset_id_is_controlled_error(tool: VendorTool):
    result = tool._run(operation="get_eol")
    assert "error" in result


def test_run_invalid_asset_id_is_controlled_error(tool: VendorTool):
    result = tool._run(operation="get_eos", asset_id="not-a-uuid")
    assert "error" in result


def test_tool_is_a_genuine_crewai_basetool():
    from crewai.tools import BaseTool

    assert issubclass(VendorTool, BaseTool)


def test_repeated_calls_are_deterministic(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_SUPPORT, support_end_date=date(2026, 1, 1))
    seed(db_session, asset)

    assert tool.get_eos(db_session, asset.id) == tool.get_eos(db_session, asset.id)
