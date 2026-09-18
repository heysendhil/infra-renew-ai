"""Pydantic API response schema for GET /vendors (Task 18.1).

Vendor is not a separate ORM entity (documented gap since Phase 2/10) -
this schema represents VendorTool.get_vendor()'s real, aggregated
Asset/Contract data per distinct vendor name, never a fabricated
Vendor record.
"""

from pydantic import BaseModel


class VendorSummaryRead(BaseModel):
    vendor_name: str
    asset_count: int
    contract_count: int
    asset_categories: list[str]
    evidence_available: bool
