"""Renewal ORM entity.

Represents a single renewal event/opportunity for a Contract. A
Contract may accumulate many Renewal records over its lifecycle
(e.g. one per renewal cycle), so this is a history/tracking table,
not a mutation of the Contract itself. Renewal, Cost, Risk, and
Recommendation are intentionally *not* full entities yet - only the
lightweight status/priority/recommendation_status fields needed to
track a renewal opportunity are captured here (Phase 2 scope).
"""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import RenewalStatus, as_sa_enum

if TYPE_CHECKING:
    from app.db.models.contract import Contract


class Renewal(Base):
    """A single renewal event/opportunity tied to one Contract."""

    __tablename__ = "renewals"

    # --- Identity ---
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    renewal_reference: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # --- Relationship: Contract 1 ── N Renewal ---
    contract_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("contracts.id", ondelete="RESTRICT", onupdate="RESTRICT"), nullable=False
    )
    contract: Mapped["Contract"] = relationship(back_populates="renewals")

    # --- Dates ---
    current_contract_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    renewal_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notice_deadline: Mapped[date | None] = mapped_column(Date, nullable=True)

    # --- Financial ---
    current_cost: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    proposed_cost: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)

    # --- Status ---
    status: Mapped[RenewalStatus] = mapped_column(
        as_sa_enum(RenewalStatus, length=16, constraint_name="ck_renewals_status_valid"), nullable=False
    )
    # Not a controlled enum (not part of the required enum set for this task):
    # a free-form label such as "low", "medium", "high", "critical".
    priority: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # --- Decision/support information ---
    # Lightweight placeholder only - the full Recommendation entity
    # and its structured schema belong to a later phase (Phase 14).
    recommendation_status: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # --- Operational ---
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        Index("ix_renewals_contract_id", "contract_id"),
        Index("ix_renewals_status", "status"),
        Index("ix_renewals_renewal_due_date", "renewal_due_date"),
        CheckConstraint("current_cost IS NULL OR current_cost >= 0", name="ck_renewals_current_cost_non_negative"),
        CheckConstraint(
            "proposed_cost IS NULL OR proposed_cost >= 0", name="ck_renewals_proposed_cost_non_negative"
        ),
        CheckConstraint("currency IS NULL OR length(currency) = 3", name="ck_renewals_currency_iso_length"),
        CheckConstraint(
            "notice_deadline IS NULL OR renewal_due_date IS NULL OR notice_deadline <= renewal_due_date",
            name="ck_renewals_notice_deadline_before_due_date",
        ),
    )

    def __repr__(self) -> str:
        return f"<Renewal id={self.id} contract_id={self.contract_id} status={self.status!r}>"
