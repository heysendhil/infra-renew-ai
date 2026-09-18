"""Core Asset ORM entity.

Represents any infrastructure asset InfraRenew AI tracks (backup
appliances, storage arrays, SAN/NAS, backup software, cloud storage
subscriptions, and other infrastructure categories). This is the
normalized foundation later phases build on - contracts, renewal
monitoring, capacity history, vendor lifecycle, risk, cost, and
recommendations - but none of those entities or relationships are
implemented here.
"""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Index,
    Numeric,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import ActiveStatus, AssetCategory, Environment, LifecycleStatus, as_sa_enum

if TYPE_CHECKING:
    from app.db.models.contract import Contract


class Asset(Base):
    """A single infrastructure asset (hardware, appliance, software, or cloud subscription)."""

    __tablename__ = "assets"

    # --- Identity ---
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[AssetCategory] = mapped_column(
        as_sa_enum(AssetCategory, length=32, constraint_name="ck_assets_category_valid"), nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- Ownership / location ---
    vendor: Mapped[str] = mapped_column(String(255), nullable=False)
    model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    environment: Mapped[Environment] = mapped_column(
        as_sa_enum(Environment, length=32, constraint_name="ck_assets_environment_valid"), nullable=False
    )
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    business_owner: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # --- Lifecycle ---
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    installation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    support_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    support_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    lifecycle_status: Mapped[LifecycleStatus] = mapped_column(
        as_sa_enum(LifecycleStatus, length=32, constraint_name="ck_assets_lifecycle_status_valid"), nullable=False
    )

    # --- Capacity ---
    capacity_total: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    capacity_unit: Mapped[str | None] = mapped_column(String(8), nullable=True)
    capacity_usable: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    capacity_utilized: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)

    # --- Financial ---
    purchase_cost: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    annual_support_cost: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)

    # --- Operational ---
    active_status: Mapped[ActiveStatus] = mapped_column(
        as_sa_enum(ActiveStatus, length=16, constraint_name="ck_assets_active_status_valid"),
        nullable=False,
        default=ActiveStatus.ACTIVE,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # --- Relationships ---
    # No cascade delete/delete-orphan: an Asset with existing Contracts
    # cannot be deleted (see Contract.asset_id's ondelete="RESTRICT"),
    # so contract/renewal history is never silently destroyed.
    contracts: Mapped[list["Contract"]] = relationship(back_populates="asset")

    __table_args__ = (
        Index("ix_assets_name", "name"),
        Index("ix_assets_vendor", "vendor"),
        Index("ix_assets_category", "category"),
        Index("ix_assets_environment", "environment"),
        Index("ix_assets_lifecycle_status", "lifecycle_status"),
        CheckConstraint("currency IS NULL OR length(currency) = 3", name="ck_assets_currency_iso_length"),
        CheckConstraint(
            "capacity_total IS NULL OR capacity_total >= 0", name="ck_assets_capacity_total_non_negative"
        ),
        CheckConstraint(
            "capacity_usable IS NULL OR capacity_usable >= 0", name="ck_assets_capacity_usable_non_negative"
        ),
        CheckConstraint(
            "capacity_utilized IS NULL OR capacity_utilized >= 0",
            name="ck_assets_capacity_utilized_non_negative",
        ),
        CheckConstraint(
            "capacity_utilized IS NULL OR capacity_usable IS NULL OR capacity_utilized <= capacity_usable",
            name="ck_assets_capacity_utilized_within_usable",
        ),
        CheckConstraint(
            "purchase_cost IS NULL OR purchase_cost >= 0", name="ck_assets_purchase_cost_non_negative"
        ),
        CheckConstraint(
            "annual_support_cost IS NULL OR annual_support_cost >= 0",
            name="ck_assets_annual_support_cost_non_negative",
        ),
    )

    def __repr__(self) -> str:
        return f"<Asset id={self.id} name={self.name!r} category={self.category!r}>"
