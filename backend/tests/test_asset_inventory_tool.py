"""Tests for AssetInventoryTool (Task 5.1).

Exercises the five capabilities both as direct Python method calls
(fast, precise) and through `_run()` (the genuine CrewAI tool
invocation path, using the tool's args_schema). Reuses the shared
`db_session` fixture (backend/tests/conftest.py) - never a live
PostgreSQL server, never a real LLM call.
"""

import uuid

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.tools.asset_inventory_tool import AssetInventoryTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Primary Storage Array",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def seed(db_session: Session, *assets: Asset) -> None:
    db_session.add_all(assets)
    db_session.commit()


@pytest.fixture()
def tool(db_session: Session) -> AssetInventoryTool:
    # Inject the shared test session via a factory, matching how the
    # real Tool opens a session per _run() invocation - but here the
    # factory just hands back the same test session every time.
    return AssetInventoryTool(session_factory=lambda: db_session)


# --- find_asset() -------------------------------------------------------------


def test_find_asset_existing(tool: AssetInventoryTool, db_session: Session):
    asset = make_asset(name="Findable")
    seed(db_session, asset)

    result = tool.find_asset(db_session, asset.id)

    assert result is not None
    assert result["name"] == "Findable"
    assert result["id"] == str(asset.id)


def test_find_asset_nonexistent_returns_none(tool: AssetInventoryTool, db_session: Session):
    assert tool.find_asset(db_session, uuid.uuid4()) is None


def test_find_asset_via_run_reports_not_found(tool: AssetInventoryTool, db_session: Session):
    result = tool._run(operation="find_asset", asset_id=str(uuid.uuid4()))
    assert result == {"found": False, "asset": None}


def test_find_asset_via_run_invalid_uuid_returns_controlled_error(tool: AssetInventoryTool):
    result = tool._run(operation="find_asset", asset_id="not-a-uuid")
    assert "error" in result


def test_find_asset_via_run_found(tool: AssetInventoryTool, db_session: Session):
    asset = make_asset(name="Run Path Asset")
    seed(db_session, asset)

    result = tool._run(operation="find_asset", asset_id=str(asset.id))

    assert result["found"] is True
    assert result["asset"]["name"] == "Run Path Asset"


# --- get_asset_details() ------------------------------------------------------


def test_get_asset_details_existing(tool: AssetInventoryTool, db_session: Session):
    asset = make_asset(name="Detailed Asset", description="Full record test")
    seed(db_session, asset)

    result = tool.get_asset_details(db_session, asset.id)

    assert result is not None
    assert result["description"] == "Full record test"


def test_get_asset_details_nonexistent_returns_none(tool: AssetInventoryTool, db_session: Session):
    assert tool.get_asset_details(db_session, uuid.uuid4()) is None


def test_find_asset_and_get_asset_details_are_distinct_capabilities(
    tool: AssetInventoryTool, db_session: Session
):
    # Documented design decision: today they share identical lookup
    # logic, but remain two separately callable, separately tested
    # capabilities per the master file's explicit naming of both.
    asset = make_asset()
    seed(db_session, asset)

    assert tool.find_asset(db_session, asset.id) == tool.get_asset_details(db_session, asset.id)
    assert AssetInventoryTool.find_asset is not AssetInventoryTool.get_asset_details


# --- get_assets_by_vendor() ---------------------------------------------------


def test_get_assets_by_vendor_matches(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="Veeam Asset", vendor="Veeam"),
        make_asset(name="NetApp Asset", vendor="NetApp"),
    )

    result = tool.get_assets_by_vendor(db_session, "Veeam")

    assert len(result) == 1
    assert result[0]["vendor"] == "Veeam"


def test_get_assets_by_vendor_no_match_returns_empty_list(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(vendor="NetApp"))

    assert tool.get_assets_by_vendor(db_session, "DoesNotExist") == []


def test_get_assets_by_vendor_via_run(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(vendor="Veeam"))

    result = tool._run(operation="get_assets_by_vendor", vendor="Veeam")

    assert result["count"] == 1


# --- get_assets_by_type() -----------------------------------------------------


def test_get_assets_by_type_matches(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="SAN Asset", category=AssetCategory.SAN),
        make_asset(name="NAS Asset", category=AssetCategory.NAS),
    )

    result = tool.get_assets_by_type(db_session, "san")

    assert len(result) == 1
    assert result[0]["category"] == "san"


def test_get_assets_by_type_no_match_returns_empty_list(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(category=AssetCategory.SAN))

    assert tool.get_assets_by_type(db_session, "nas") == []


def test_get_assets_by_type_invalid_category_returns_empty_list_not_error(
    tool: AssetInventoryTool, db_session: Session
):
    seed(db_session, make_asset(category=AssetCategory.SAN))

    assert tool.get_assets_by_type(db_session, "not_a_real_category") == []


# --- search_assets() ----------------------------------------------------------


def test_search_assets_by_name_substring_case_insensitive(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(name="Primary Backup Appliance"), make_asset(name="Secondary NAS"))

    result = tool.search_assets(db_session, name="backup")

    assert len(result) == 1
    assert "Backup" in result[0]["name"]


def test_search_assets_by_multiple_filters_combined(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="Prod SAN", category=AssetCategory.SAN, environment=Environment.PRODUCTION),
        make_asset(name="Dev SAN", category=AssetCategory.SAN, environment=Environment.DEVELOPMENT),
    )

    result = tool.search_assets(db_session, category=AssetCategory.SAN, environment=Environment.PRODUCTION)

    assert len(result) == 1
    assert result[0]["name"] == "Prod SAN"


def test_search_assets_no_match_returns_empty_list(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(name="Only Asset"))

    assert tool.search_assets(db_session, name="nonexistent") == []


def test_search_assets_with_no_filters_returns_all(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(name="A"), make_asset(name="B"))

    assert len(tool.search_assets(db_session)) == 2


def test_search_assets_is_not_free_text_interpreted(tool: AssetInventoryTool):
    # search_assets has no free-form query parameter at all - the
    # args_schema only exposes structured fields.
    fields = tool.args_schema.model_fields
    assert "query" not in fields
    assert {"name", "category", "vendor", "environment"}.issubset(fields.keys())


# --- Determinism ---------------------------------------------------------------


def test_repeated_calls_are_deterministic(tool: AssetInventoryTool, db_session: Session):
    asset = make_asset(name="Deterministic Asset")
    seed(db_session, asset)

    first = tool.find_asset(db_session, asset.id)
    second = tool.find_asset(db_session, asset.id)

    assert first == second


def test_repeated_search_calls_are_deterministically_ordered(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(name="Zebra"), make_asset(name="Apple"), make_asset(name="Mango"))

    first = [a["name"] for a in tool.search_assets(db_session)]
    second = [a["name"] for a in tool.search_assets(db_session)]

    assert first == second == sorted(first)


# --- Error handling / controlled failures --------------------------------------


def test_run_missing_required_field_returns_controlled_error(tool: AssetInventoryTool):
    result = tool._run(operation="get_assets_by_vendor")  # vendor missing
    assert "error" in result


def test_run_invalid_operation_returns_controlled_error(tool: AssetInventoryTool):
    result = tool._run(operation="not_a_real_operation")
    assert "error" in result


def test_run_unexpected_exception_is_controlled_not_fabricated(
    tool: AssetInventoryTool, db_session: Session, monkeypatch
):
    def _boom(self, db, asset_id):
        raise RuntimeError("simulated unexpected failure")

    monkeypatch.setattr(AssetInventoryTool, "find_asset", _boom)

    result = tool._run(operation="find_asset", asset_id=str(uuid.uuid4()))

    assert "error" in result
    assert "asset" not in result  # no fabricated data alongside the error


# --- No LLM / no HTTP dependency (structural checks) ---------------------------


def test_tool_is_a_genuine_crewai_basetool():
    from crewai.tools import BaseTool

    assert issubclass(AssetInventoryTool, BaseTool)


def test_tool_module_does_not_import_fastapi_or_httpx():
    import app.tools.asset_inventory_tool as module

    import_lines = [
        line.strip()
        for line in open(module.__file__)
        if line.strip().startswith("import ") or line.strip().startswith("from ")
    ]
    joined = "\n".join(import_lines).lower()
    assert "fastapi" not in joined
    assert "httpx" not in joined
    assert "requests" not in joined
