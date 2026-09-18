"""Pydantic API response schema for Asset (Task 4.1).

Read-only representation of `app.db.models.asset.Asset` for the Asset
Inventory API. This is the API contract - SQLAlchemy ORM objects are
never returned directly to a client.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.db.models.enums import ActiveStatus, AssetCategory, Environment, LifecycleStatus


class AssetRead(BaseModel):
    """API representation of an Asset."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    category: AssetCategory
    description: str | None

    vendor: str
    model: str | None
    serial_number: str | None
    environment: Environment
    location: str | None
    business_owner: str | None

    purchase_date: date | None
    installation_date: date | None
    support_start_date: date | None
    support_end_date: date | None
    lifecycle_status: LifecycleStatus

    capacity_total: float | None
    capacity_unit: str | None
    capacity_usable: float | None
    capacity_utilized: float | None

    purchase_cost: float | None
    annual_support_cost: float | None
    currency: str | None

    active_status: ActiveStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime
