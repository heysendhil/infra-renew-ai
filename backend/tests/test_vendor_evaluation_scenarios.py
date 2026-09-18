"""Phase 10 evaluation scenarios for VendorTool.

The master file defines no separate "Task 10.3 evaluation" (unlike
Phase 9's Task 9.3) - Phase 10 has only Tasks 10.1 and 10.2. This file
still exercises VendorTool thoroughly, per this session's general
"Test all Phase 10 requirements" instruction, without inventing a
master-file task that does not exist.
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


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def tool(db_session: Session) -> VendorTool:
    return VendorTool(session_factory=lambda: db_session)


def test_scenario_known_vendor_with_multiple_categories(tool: VendorTool, db_session: Session):
    seed(
        db_session,
        make_asset(vendor="Dell EMC", category=AssetCategory.STORAGE_ARRAY),
        make_asset(vendor="Dell EMC", category=AssetCategory.SAN),
    )

    result = tool.get_vendor(db_session, "Dell EMC")

    assert result["asset_count"] == 2
    assert set(result["asset_categories"]) == {"storage_array", "san"}


def test_scenario_unknown_vendor(tool: VendorTool, db_session: Session):
    result = tool.get_vendor(db_session, "Nonexistent Vendor Inc")
    assert result["evidence_available"] is False


def test_scenario_asset_already_end_of_life(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_LIFE)
    seed(db_session, asset)

    result = tool.get_eol(db_session, asset.id)

    assert result["is_end_of_life"] is True
    assert result["eol_date_evidence_available"] is False  # honest: no date field exists


def test_scenario_asset_end_of_support_with_date(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_SUPPORT, support_end_date=date(2026, 3, 1))
    seed(db_session, asset)

    result = tool.get_eos(db_session, asset.id)

    assert result["is_end_of_support"] is True
    assert result["support_end_date"] == "2026-03-01"


def test_scenario_asset_active_not_eol_not_eos(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.ACTIVE, support_end_date=date(2028, 1, 1))
    seed(db_session, asset)

    eol = tool.get_eol(db_session, asset.id)
    eos = tool.get_eos(db_session, asset.id)

    assert eol["is_end_of_life"] is False
    assert eos["is_end_of_support"] is False


def test_scenario_upgrade_options_never_fabricated(tool: VendorTool, db_session: Session):
    asset = make_asset(lifecycle_status=LifecycleStatus.END_OF_LIFE)  # even for an EOL asset
    seed(db_session, asset)

    result = tool.get_upgrade_options(db_session, asset.id)

    assert result["upgrade_options"] == []
    assert result["evidence_available"] is False


def test_scenario_missing_asset_across_all_asset_level_operations(tool: VendorTool, db_session: Session):
    missing_id = uuid.uuid4()

    assert tool.get_eol(db_session, missing_id) is None
    assert tool.get_eos(db_session, missing_id) is None
    assert tool.get_upgrade_options(db_session, missing_id) is None


def test_scenario_mixed_lifecycle_vendor_breakdown(tool: VendorTool, db_session: Session):
    seed(
        db_session,
        make_asset(vendor="Veritas", lifecycle_status=LifecycleStatus.ACTIVE),
        make_asset(vendor="Veritas", lifecycle_status=LifecycleStatus.END_OF_LIFE),
        make_asset(vendor="Veritas", lifecycle_status=LifecycleStatus.END_OF_SUPPORT),
        make_asset(vendor="Veritas", lifecycle_status=LifecycleStatus.DECOMMISSIONED),
    )

    result = tool.get_vendor_lifecycle(db_session, "Veritas")

    assert result["lifecycle_status_breakdown"] == {
        "active": 1,
        "end_of_life": 1,
        "end_of_support": 1,
        "decommissioned": 1,
    }


def test_scenario_invalid_asset_id(tool: VendorTool):
    result = tool._run(operation="get_eol", asset_id="not-a-uuid")
    assert "error" in result


def test_scenario_deterministic_vendor_aggregation(tool: VendorTool, db_session: Session):
    seed(db_session, make_asset(vendor="NetApp"), make_asset(vendor="NetApp"))

    first = tool.get_vendor(db_session, "NetApp")
    second = tool.get_vendor(db_session, "NetApp")

    assert first == second
