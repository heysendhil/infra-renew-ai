"""Contract API (Task 18.1) - read-only.

GET /contracts
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.models.contract import Contract
from app.db.session import get_db
from app.schemas.contract import ContractRead

router = APIRouter(prefix="/contracts", tags=["contracts"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


@router.get("", response_model=list[ContractRead])
def list_contracts(
    limit: int = Query(DEFAULT_LIMIT, gt=0, le=MAX_LIMIT),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[Contract]:
    # Contract.name is not unique, so id is a tiebreaker - keeps list
    # endpoints deterministically ordered across requests/pages.
    return db.query(Contract).order_by(Contract.name, Contract.id).offset(offset).limit(limit).all()
