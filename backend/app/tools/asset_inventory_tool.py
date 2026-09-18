"""AssetInventoryTool (Task 5.1) - deterministic CrewAI tool.

Capabilities (per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 5, Task 5.1):
    find_asset(), search_assets(), get_asset_details(),
    get_assets_by_vendor(), get_assets_by_type()

Architecture (per docs/phases/phase-05-asset-inventory-tool/):
    Future CrewAI Agent -> AssetInventoryTool -> SQLAlchemy Session
    -> Asset ORM -> PostgreSQL

This Tool never calls the Phase 4 FastAPI HTTP endpoints, and never
uses an LLM to filter, decide SQL conditions, or infer/fabricate a
value. All five capabilities are plain, deterministic SQLAlchemy
queries against the existing `Asset` model - the same data access
`backend/app/api/assets.py` performs, just reached directly rather
than over HTTP.

Design decisions (labeled explicitly - not in the master task text):
- `find_asset()` and `get_asset_details()` are kept as two distinct
  capabilities, per the master file's explicit listing of both, even
  though today's Asset schema gives them identical underlying logic
  (a single by-ID lookup). `find_asset()` represents "locate/resolve
  by identifier"; `get_asset_details()` represents "retrieve the full
  record for an already-known identifier." No slimmer "existence
  only" representation exists yet to differentiate them further.
- `search_assets()` uses explicit, structured, typed filter
  parameters (name substring, category, vendor, environment) -
  never a free-form/natural-language query string.
- `get_assets_by_type()` mirrors Phase 4's API behavior: an
  unrecognized category value returns an empty list, not an error.
- The Tool holds a `session_factory` (defaulting to the real
  `SessionLocal`), not a live `Session`, as a private attribute -
  `_run()` opens and closes one session per invocation, exactly as
  `get_db()` does per HTTP request. Tests inject a different factory
  to use the shared SQLite test database instead.
"""

import uuid
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.models.asset import Asset
from app.db.models.enums import AssetCategory, Environment
from app.db.session import SessionLocal
from app.schemas.asset import AssetRead

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover - CrewAI is a required dependency for this tool
    raise ImportError(
        "crewai is required to use AssetInventoryTool (Phase 5, Task 5.1). "
        "Install it in the backend virtual environment: pip install crewai"
    ) from exc

Operation = Literal[
    "find_asset",
    "search_assets",
    "get_asset_details",
    "get_assets_by_vendor",
    "get_assets_by_type",
]


class AssetInventoryToolInput(BaseModel):
    """Structured, typed input for AssetInventoryTool.

    Only the fields relevant to `operation` need to be supplied.
    There is no free-form/natural-language query field - this is a
    deliberate design decision so filtering can never be delegated
    to an LLM's interpretation of a text string.
    """

    operation: Operation = Field(description="Which capability to invoke.")
    asset_id: str | None = Field(default=None, description="Asset UUID - for find_asset/get_asset_details.")
    vendor: str | None = Field(default=None, description="Exact vendor name - for get_assets_by_vendor.")
    asset_type: str | None = Field(default=None, description="Asset category value - for get_assets_by_type.")
    name: str | None = Field(default=None, description="Case-insensitive name substring - for search_assets.")
    category: AssetCategory | None = Field(default=None, description="Exact category - for search_assets.")
    environment: Environment | None = Field(default=None, description="Exact environment - for search_assets.")


def _ordered(db: Session):
    # Same ordering convention as backend/app/api/assets.py - Asset.name
    # is not unique, so id is a tiebreaker for deterministic results.
    return db.query(Asset).order_by(Asset.name, Asset.id)


def _to_read(asset: Asset) -> dict:
    return AssetRead.model_validate(asset).model_dump(mode="json")


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid asset_id: {raw!r} is not a valid UUID") from exc


class AssetInventoryTool(BaseTool):
    """Deterministic CrewAI tool exposing the five Asset Inventory capabilities."""

    name: str = "AssetInventoryTool"
    description: str = (
        "Look up infrastructure assets deterministically from the database. "
        "Operations: find_asset, search_assets, get_asset_details, "
        "get_assets_by_vendor, get_assets_by_type. Never fabricates an asset - "
        "returns an explicit not-found/empty result when nothing matches."
    )
    args_schema: type[BaseModel] = AssetInventoryToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory

    # --- The five capabilities (plain, directly unit-testable methods) ---

    def find_asset(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        """Locate a single asset by its unique identifier."""
        asset = db.get(Asset, asset_id)
        return _to_read(asset) if asset is not None else None

    def get_asset_details(self, db: Session, asset_id: uuid.UUID) -> dict | None:
        """Retrieve the complete record for an already-identified asset."""
        asset = db.get(Asset, asset_id)
        return _to_read(asset) if asset is not None else None

    def get_assets_by_vendor(self, db: Session, vendor: str) -> list[dict]:
        """Return all assets from one vendor (exact, deterministic match)."""
        assets = _ordered(db).filter(Asset.vendor == vendor).all()
        return [_to_read(a) for a in assets]

    def get_assets_by_type(self, db: Session, asset_type: str) -> list[dict]:
        """Return all assets of one category. Unrecognized category -> []."""
        try:
            category = AssetCategory(asset_type)
        except ValueError:
            return []
        assets = _ordered(db).filter(Asset.category == category).all()
        return [_to_read(a) for a in assets]

    def search_assets(
        self,
        db: Session,
        *,
        name: str | None = None,
        category: AssetCategory | None = None,
        vendor: str | None = None,
        environment: Environment | None = None,
    ) -> list[dict]:
        """Search assets using explicit, structured, typed filters (AND-combined)."""
        query = _ordered(db)
        if name:
            query = query.filter(Asset.name.ilike(f"%{name}%"))
        if category is not None:
            query = query.filter(Asset.category == category)
        if vendor:
            query = query.filter(Asset.vendor == vendor)
        if environment is not None:
            query = query.filter(Asset.environment == environment)
        return [_to_read(a) for a in query.all()]

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        """Dispatch a CrewAI tool call to the matching capability.

        Always returns a structured (JSON-serializable) dict - never
        raises out to the caller and never fabricates a result on
        failure; unexpected errors are reported as {"error": ...}.
        """
        try:
            parsed = AssetInventoryToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        db = self._session_factory()
        try:
            return self._dispatch(db, parsed)
        except ValueError as exc:
            return {"error": str(exc)}
        except Exception as exc:  # controlled error, never fabricated data
            return {"error": f"unexpected error: {exc}"}
        finally:
            db.close()

    def _dispatch(self, db: Session, parsed: AssetInventoryToolInput) -> dict:
        if parsed.operation == "find_asset":
            if not parsed.asset_id:
                raise ValueError("asset_id is required for find_asset")
            result = self.find_asset(db, _parse_uuid(parsed.asset_id))
            return {"found": result is not None, "asset": result}

        if parsed.operation == "get_asset_details":
            if not parsed.asset_id:
                raise ValueError("asset_id is required for get_asset_details")
            result = self.get_asset_details(db, _parse_uuid(parsed.asset_id))
            return {"found": result is not None, "asset": result}

        if parsed.operation == "get_assets_by_vendor":
            if not parsed.vendor:
                raise ValueError("vendor is required for get_assets_by_vendor")
            assets = self.get_assets_by_vendor(db, parsed.vendor)
            return {"count": len(assets), "assets": assets}

        if parsed.operation == "get_assets_by_type":
            if not parsed.asset_type:
                raise ValueError("asset_type is required for get_assets_by_type")
            assets = self.get_assets_by_type(db, parsed.asset_type)
            return {"count": len(assets), "assets": assets}

        if parsed.operation == "search_assets":
            assets = self.search_assets(
                db,
                name=parsed.name,
                category=parsed.category,
                vendor=parsed.vendor,
                environment=parsed.environment,
            )
            return {"count": len(assets), "assets": assets}

        raise ValueError(f"unknown operation: {parsed.operation}")  # unreachable given Literal typing
