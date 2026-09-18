"""Pydantic API response schema for Contract (Task 18.1).

Read-only representation of `app.db.models.contract.Contract` for the
Contract API. This is the API contract - SQLAlchemy ORM objects are
never returned directly to a client.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.db.models.enums import ContractStatus, ContractType


class ContractRead(BaseModel):
    """API representation of a Contract."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contract_number: str | None
    name: str
    contract_type: ContractType

    asset_id: UUID
    vendor_name: str
    vendor_contract_reference: str | None

    start_date: date | None
    end_date: date | None
    renewal_date: date | None
    notice_period_days: int | None
    auto_renewal: bool
    status: ContractStatus

    contract_value: float | None
    recurring_cost: float | None
    currency: str | None
    payment_frequency: str | None

    owner_team: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
