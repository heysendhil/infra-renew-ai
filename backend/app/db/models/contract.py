"""Contract ORM entity.

Represents a commercial/support/licensing agreement associated with
an infrastructure Asset - maintenance, support, warranty, software
license, or (cloud) subscription. An Asset may have many Contracts
over its lifetime; each Contract may have many Renewal events (see
renewal.py). Vendor is not yet a separate entity (Phase 2 scope), so
vendor information is captured directly on the Contract.
"""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import ContractStatus, ContractType, as_sa_enum

if TYPE_CHECKING:
    from app.db.models.asset import Asset
    from app.db.models.renewal import Renewal


class Contract(Base):
    """A single commercial/support/licensing agreement tied to one Asset."""

    __tablename__ = "contracts"

    # --- Identity ---
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contract_number: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    contract_type: Mapped[ContractType] = mapped_column(
        as_sa_enum(ContractType, length=32, constraint_name="ck_contracts_contract_type_valid"), nullable=False
    )

    # --- Relationship: Asset 1 ── N Contract ---
    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assets.id", ondelete="RESTRICT", onupdate="RESTRICT"), nullable=False
    )
    asset: Mapped["Asset"] = relationship(back_populates="contracts")

    # --- Vendor ---
    vendor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    vendor_contract_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # --- Lifecycle ---
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    renewal_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notice_period_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    auto_renewal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[ContractStatus] = mapped_column(
        as_sa_enum(ContractStatus, length=32, constraint_name="ck_contracts_status_valid"), nullable=False
    )

    # --- Financial ---
    contract_value: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    recurring_cost: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    # Not a controlled enum (not part of the required enum set for this task):
    # a free-form label such as "monthly", "quarterly", "annual", "one_time".
    payment_frequency: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # --- Operational ---
    owner_team: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # --- Relationships ---
    # No cascade delete/delete-orphan: a Contract with existing Renewal
    # records cannot be deleted (see Renewal.contract_id's
    # ondelete="RESTRICT"), so renewal history is never silently lost.
    renewals: Mapped[list["Renewal"]] = relationship(back_populates="contract")

    __table_args__ = (
        # No separate Index for contract_number: `unique=True` above
        # already creates a UniqueConstraint, which PostgreSQL (and
        # SQLite) backs with its own unique index - a second explicit
        # index on the same single column would be redundant.
        Index("ix_contracts_asset_id", "asset_id"),
        Index("ix_contracts_status", "status"),
        Index("ix_contracts_end_date", "end_date"),
        CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="ck_contracts_end_date_after_start_date",
        ),
        CheckConstraint(
            "notice_period_days IS NULL OR notice_period_days >= 0", name="ck_contracts_notice_period_non_negative"
        ),
        CheckConstraint(
            "contract_value IS NULL OR contract_value >= 0", name="ck_contracts_contract_value_non_negative"
        ),
        CheckConstraint(
            "recurring_cost IS NULL OR recurring_cost >= 0", name="ck_contracts_recurring_cost_non_negative"
        ),
        CheckConstraint("currency IS NULL OR length(currency) = 3", name="ck_contracts_currency_iso_length"),
    )

    def __repr__(self) -> str:
        return f"<Contract id={self.id} name={self.name!r} status={self.status!r}>"
