"""Pydantic API response schema for GET /renewals/upcoming (Task 18.1).

Not a representation of the `Renewal` ORM model (Phase 2.3) - that
table records discrete renewal *events*, which Phase 3's synthetic
data never populated. This schema instead represents a Contract's
real end_date combined with RenewalMonitoringTool's deterministic
days-to-expiry/renewal-window calculation (Phase 8) - real,
evidence-backed "is this contract coming up for renewal" data, never
fabricated.
"""

from datetime import date
from uuid import UUID

from pydantic import BaseModel


class UpcomingRenewalRead(BaseModel):
    contract_id: UUID
    asset_id: UUID
    vendor_name: str
    end_date: date
    days_to_expiry: int
    renewal_window: str
