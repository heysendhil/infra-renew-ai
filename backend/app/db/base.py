"""Declarative base for all future ORM entities.

No concrete entities (Asset, Contract, Vendor, Renewal, ...) are
defined here. Those belong to their own dedicated tasks (Phase 2.1+
in the master task plan). This module only establishes the shared
base class future models will inherit from.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
