"""Vendor API (Task 18.1) - read-only.

GET /vendors

Vendor is not a separate ORM entity (documented gap since Phase 2/10):
each distinct vendor name found across Assets is summarized via
VendorTool.get_vendor()'s real, aggregated Asset/Contract data.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.models.asset import Asset
from app.db.session import get_db
from app.schemas.vendor import VendorSummaryRead
from app.tools.vendor_tool import VendorTool

router = APIRouter(prefix="/vendors", tags=["vendors"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


@router.get("", response_model=list[VendorSummaryRead])
def list_vendors(
    limit: int = Query(DEFAULT_LIMIT, gt=0, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[VendorSummaryRead]:
    vendor_names = [
        row[0]
        for row in db.query(Asset.vendor).distinct().order_by(Asset.vendor).offset(offset).limit(limit).all()
    ]
    tool = VendorTool(session_factory=lambda: db)
    return [VendorSummaryRead(**tool.get_vendor(db, name)) for name in vendor_names]
