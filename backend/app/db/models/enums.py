"""Controlled-value enums shared by ORM entities.

Each enum is a plain string-valued `enum.Enum`, mapped through
SQLAlchemy's generic `Enum` type with `native_enum=False`. That
stores values as a plain VARCHAR with a CHECK constraint instead of a
PostgreSQL native ENUM type, so a new category (e.g. a future asset
category) can be added later by extending the Python enum plus a
lightweight constraint migration - never a
PostgreSQL `ALTER TYPE ... ADD VALUE`, and never a schema redesign.
"""

import enum

from sqlalchemy import Enum


def as_sa_enum(enum_cls: type[enum.Enum], length: int, constraint_name: str) -> Enum:
    """Build a portable (non-native) SQLAlchemy Enum column type.

    Stores each member's `.value` (not its `.name`) so the database
    holds the readable, lowercase string form. `create_constraint=True`
    adds a DB-level CHECK constraint (SQLAlchemy 2.x defaults this to
    False for non-native enums) so invalid values are rejected even
    outside the ORM - e.g. a raw SQL script or a future migration.
    """
    return Enum(
        enum_cls,
        name=constraint_name,
        native_enum=False,
        validate_strings=True,
        create_constraint=True,
        length=length,
        values_callable=lambda members: [member.value for member in members],
    )


class AssetCategory(str, enum.Enum):
    """Infrastructure asset categories. Extensible: add new members here."""

    BACKUP_APPLIANCE = "backup_appliance"
    STORAGE_ARRAY = "storage_array"
    SAN = "san"
    NAS = "nas"
    BACKUP_SOFTWARE = "backup_software"
    CLOUD_STORAGE = "cloud_storage"
    OTHER_INFRASTRUCTURE = "other_infrastructure"


class Environment(str, enum.Enum):
    PRODUCTION = "production"
    NON_PRODUCTION = "non_production"
    STAGING = "staging"
    DEVELOPMENT = "development"
    TEST = "test"
    DISASTER_RECOVERY = "disaster_recovery"


class LifecycleStatus(str, enum.Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    END_OF_LIFE = "end_of_life"
    END_OF_SUPPORT = "end_of_support"
    RETIRED = "retired"
    DECOMMISSIONED = "decommissioned"


class ActiveStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ContractType(str, enum.Enum):
    MAINTENANCE = "maintenance"
    SUPPORT = "support"
    WARRANTY = "warranty"
    SOFTWARE_LICENSE = "software_license"
    SUBSCRIPTION = "subscription"
    CLOUD_SUBSCRIPTION = "cloud_subscription"
    OTHER = "other"


class ContractStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    EXPIRING = "expiring"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    TERMINATED = "terminated"


class RenewalStatus(str, enum.Enum):
    UPCOMING = "upcoming"
    DUE = "due"
    IN_PROGRESS = "in_progress"
    RENEWED = "renewed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
