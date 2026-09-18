"""Static synthetic reference data.

Vendor names are recognizable real infrastructure vendors (explicitly
allowed per the project's synthetic-data rules), used only as
plausible labels - every asset/contract/renewal record built from
them is entirely synthetic. No customer, employee, or confidential
information appears anywhere in this module.
"""

from app.db.models.enums import AssetCategory

CURRENCY = "USD"
CAPACITY_UNIT = "TB"

VENDOR_NAMES_BY_ASSET_CATEGORY: dict[AssetCategory, list[str]] = {
    AssetCategory.BACKUP_APPLIANCE: ["Veeam", "Commvault", "Rubrik"],
    AssetCategory.STORAGE_ARRAY: ["NetApp", "Dell EMC", "Pure Storage"],
    AssetCategory.SAN: ["Dell EMC", "HPE", "Brocade"],
    AssetCategory.NAS: ["NetApp", "Synology", "QNAP"],
    AssetCategory.BACKUP_SOFTWARE: ["Veeam", "Commvault", "Veritas"],
    AssetCategory.CLOUD_STORAGE: ["AWS", "Azure", "Google Cloud"],
    AssetCategory.OTHER_INFRASTRUCTURE: ["Cisco", "VMware", "Lenovo", "IBM"],
}

# (min_tb, max_tb) plausible total-capacity range per category.
# Categories with no meaningful "capacity" (e.g. pure software/cloud
# subscriptions) are omitted - the generator treats a missing entry
# as "capacity does not apply to this asset".
CAPACITY_RANGE_TB_BY_CATEGORY: dict[AssetCategory, tuple[int, int]] = {
    AssetCategory.BACKUP_APPLIANCE: (20, 400),
    AssetCategory.STORAGE_ARRAY: (50, 1000),
    AssetCategory.SAN: (50, 800),
    AssetCategory.NAS: (10, 200),
    AssetCategory.CLOUD_STORAGE: (10, 500),
}

# (min, max) plausible annual support/recurring cost range (USD) per category.
ANNUAL_COST_RANGE_BY_CATEGORY: dict[AssetCategory, tuple[int, int]] = {
    AssetCategory.BACKUP_APPLIANCE: (4000, 20000),
    AssetCategory.STORAGE_ARRAY: (8000, 45000),
    AssetCategory.SAN: (6000, 35000),
    AssetCategory.NAS: (1500, 9000),
    AssetCategory.BACKUP_SOFTWARE: (3000, 18000),
    AssetCategory.CLOUD_STORAGE: (2000, 25000),
    AssetCategory.OTHER_INFRASTRUCTURE: (2000, 15000),
}

# Purchase/capital cost is roughly a multiple of annual cost for
# hardware categories; software/cloud subscriptions have no capital cost.
PURCHASE_COST_MULTIPLIER_BY_CATEGORY: dict[AssetCategory, float] = {
    AssetCategory.BACKUP_APPLIANCE: 4.0,
    AssetCategory.STORAGE_ARRAY: 5.0,
    AssetCategory.SAN: 5.0,
    AssetCategory.NAS: 3.0,
}
