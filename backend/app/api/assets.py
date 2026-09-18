"""Asset Inventory API (Task 4.1) - read-only.

GET /assets
GET /assets/{asset_id}
GET /assets/vendor/{vendor}
GET /assets/type/{asset_type}

No write operations exist here by design - this phase is read-only.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Query as OrmQuery
from sqlalchemy.orm import Session

from app.db.models.asset import Asset
from app.db.models.enums import AssetCategory
from app.db.session import get_db
from app.schemas.asset import AssetRead

router = APIRouter(prefix="/assets", tags=["assets"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def _ordered_assets(db: Session) -> OrmQuery:
    # Asset.name is not unique, so id is a tiebreaker - keeps list
    # endpoints deterministically ordered across requests/pages.
    return db.query(Asset).order_by(Asset.name, Asset.id)


@router.get("", response_model=list[AssetRead])
def list_assets(
    limit: int = Query(DEFAULT_LIMIT, gt=0, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[Asset]:
    return _ordered_assets(db).offset(offset).limit(limit).all()


@router.get("/vendor/{vendor}", response_model=list[AssetRead])
def list_assets_by_vendor(vendor: str, db: Session = Depends(get_db)) -> list[Asset]:
    return _ordered_assets(db).filter(Asset.vendor == vendor).all()


@router.get("/type/{asset_type}", response_model=list[AssetRead])
def list_assets_by_type(asset_type: str, db: Session = Depends(get_db)) -> list[Asset]:
    # asset_type maps to the Asset.category column/enum. An
    # unrecognized value (not a valid AssetCategory member) is treated
    # the same as a recognized category with zero matches: 200 [].
    # This keeps behavior consistent with the vendor endpoint (which
    # has no fixed value set either) rather than adding a separate
    # 422 case for this one filter.
    try:
        category = AssetCategory(asset_type)
    except ValueError:
        return []
    return _ordered_assets(db).filter(Asset.category == category).all()


@router.get("/{asset_id}", response_model=AssetRead)
def get_asset(asset_id: uuid.UUID, db: Session = Depends(get_db)) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset
