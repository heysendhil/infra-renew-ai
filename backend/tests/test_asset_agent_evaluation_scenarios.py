"""Task 6.2 — Asset Agent evaluation scenarios.

Master file requirement: "Create at least 10 deterministic scenarios
covering exact asset, vendor/type filtering, expiry filtering,
missing asset and multiple matches. Success requires no invented
assets."

IMPORTANT — scope of what is actually verified here:

No LLM API key is configured in this environment, so an actual
`crew.kickoff()` run (the Agent reasoning over a request and
generating cited text) has not been exercised - see
docs/phases/phase-06-asset-inventory-agent/understanding.md's Known
Limitations section. What these 12 scenarios verify instead is the
deterministic foundation the Agent's citations would be built on: for
each named scenario category, AssetInventoryTool - the Agent's *only*
data source, per the Agent/Tool architecture - returns exactly the
correct real data, with no fabrication, for the exact tool call an
agent handling that scenario would need to make. Since the Agent
cannot report anything except what the Tool returns, correct Tool
behavior across every category is the necessary condition for "no
invented assets" - it is not, by itself, proof that a live LLM would
always faithfully relay it, which remains untested here for the
stated reason.
"""

import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.tools.asset_inventory_tool import AssetInventoryTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.agent, pytest.mark.integration]



def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Evaluation Asset",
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
    return AssetInventoryTool(session_factory=lambda: db_session)


# Scenario 1 — Exact asset, found.
def test_scenario_01_exact_asset_found(tool: AssetInventoryTool, db_session: Session):
    asset = make_asset(name="Scenario 1 Asset")
    seed(db_session, asset)

    result = tool._run(operation="find_asset", asset_id=str(asset.id))

    assert result["found"] is True
    assert result["asset"]["id"] == str(asset.id)
    assert result["asset"]["name"] == "Scenario 1 Asset"


# Scenario 2 — Exact asset, full details.
def test_scenario_02_exact_asset_full_details(tool: AssetInventoryTool, db_session: Session):
    asset = make_asset(name="Scenario 2 Asset", vendor="Dell EMC", description="Detail evidence check")
    seed(db_session, asset)

    result = tool._run(operation="get_asset_details", asset_id=str(asset.id))

    assert result["found"] is True
    assert result["asset"]["vendor"] == "Dell EMC"
    assert result["asset"]["description"] == "Detail evidence check"


# Scenario 3 — Vendor filtering, matches exist.
def test_scenario_03_vendor_filtering_with_matches(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="Veeam A", vendor="Veeam"),
        make_asset(name="Veeam B", vendor="Veeam"),
        make_asset(name="NetApp A", vendor="NetApp"),
    )

    result = tool._run(operation="get_assets_by_vendor", vendor="Veeam")

    assert result["count"] == 2
    names = {a["name"] for a in result["assets"]}
    assert names == {"Veeam A", "Veeam B"}


# Scenario 4 — Vendor filtering, no matches (agent must report zero, not guess).
def test_scenario_04_vendor_filtering_no_matches(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(vendor="NetApp"))

    result = tool._run(operation="get_assets_by_vendor", vendor="Nonexistent Vendor")

    assert result == {"count": 0, "assets": []}


# Scenario 5 — Type filtering, matches exist.
def test_scenario_05_type_filtering_with_matches(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="SAN 1", category=AssetCategory.SAN),
        make_asset(name="NAS 1", category=AssetCategory.NAS),
    )

    result = tool._run(operation="get_assets_by_type", asset_type="san")

    assert result["count"] == 1
    assert result["assets"][0]["name"] == "SAN 1"


# Scenario 6 — Type filtering, no matches.
def test_scenario_06_type_filtering_no_matches(tool: AssetInventoryTool, db_session: Session):
    seed(db_session, make_asset(category=AssetCategory.SAN))

    result = tool._run(operation="get_assets_by_type", asset_type="cloud_storage")

    assert result == {"count": 0, "assets": []}


# Scenario 7 — Expiry-relevant evidence available (asset carries a
# support_end_date the agent could cite when asked about expiry).
def test_scenario_07_expiry_evidence_available(tool: AssetInventoryTool, db_session: Session):
    soon = date.today() + timedelta(days=25)
    asset = make_asset(name="Expiring Soon Asset", support_end_date=soon)
    seed(db_session, asset)

    result = tool._run(operation="get_asset_details", asset_id=str(asset.id))

    assert result["asset"]["support_end_date"] == soon.isoformat()


# Scenario 8 — Expiry-relevant evidence unavailable (agent must say
# "unavailable", never invent a plausible date).
def test_scenario_08_expiry_evidence_unavailable_is_reported_as_none(
    tool: AssetInventoryTool, db_session: Session
):
    asset = make_asset(name="No Expiry Data Asset", support_end_date=None)
    seed(db_session, asset)

    result = tool._run(operation="get_asset_details", asset_id=str(asset.id))

    assert result["asset"]["support_end_date"] is None


# Scenario 9 — Missing asset (nonexistent UUID).
def test_scenario_09_missing_asset_reported_explicitly(tool: AssetInventoryTool, db_session: Session):
    result = tool._run(operation="find_asset", asset_id=str(uuid.uuid4()))

    assert result["found"] is False
    assert result["asset"] is None


# Scenario 10 — Missing asset (malformed identifier - a request an
# agent might receive verbatim from a user).
def test_scenario_10_missing_asset_invalid_identifier_is_a_controlled_error(tool: AssetInventoryTool):
    result = tool._run(operation="find_asset", asset_id="definitely-not-a-uuid")

    assert "error" in result
    assert "asset" not in result


# Scenario 11 — Multiple matches via structured search (e.g. "find all
# production SAN assets").
def test_scenario_11_multiple_matches_via_structured_search(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        make_asset(name="Prod SAN 1", category=AssetCategory.SAN, environment=Environment.PRODUCTION),
        make_asset(name="Prod SAN 2", category=AssetCategory.SAN, environment=Environment.PRODUCTION),
        make_asset(name="Dev SAN 1", category=AssetCategory.SAN, environment=Environment.DEVELOPMENT),
    )

    result = tool._run(operation="search_assets", category="san", environment="production")

    assert result["count"] == 2
    names = {a["name"] for a in result["assets"]}
    assert names == {"Prod SAN 1", "Prod SAN 2"}


# Scenario 12 — Multiple matches must not leak assets from other
# categories/vendors (the exact count seeded is the exact count
# returned - nothing invented, nothing omitted).
def test_scenario_12_multiple_matches_are_exact_no_leakage(tool: AssetInventoryTool, db_session: Session):
    seed(
        db_session,
        *[make_asset(name=f"Vendor X Asset {i}", vendor="Vendor X") for i in range(4)],
        make_asset(name="Vendor Y Asset", vendor="Vendor Y"),
    )

    result = tool._run(operation="get_assets_by_vendor", vendor="Vendor X")

    assert result["count"] == 4
    assert all(a["vendor"] == "Vendor X" for a in result["assets"])
