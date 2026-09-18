"""Automated database verification queries for the seeded dataset.

Read-only SQLAlchemy queries used both by tests
(test_synthetic_data_dataset_quality.py) and by the seed CLI's
post-seed summary. Deliberately not exposed as API endpoints - that
is explicitly out of scope for Phase 3.
"""

from collections import Counter
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Asset, Contract, Renewal
from app.db.models.enums import (
    AssetCategory,
    ContractStatus,
    ContractType,
    Environment,
    LifecycleStatus,
    RenewalStatus,
)

HIGH_UTILIZATION_THRESHOLD = 0.85
LOW_UTILIZATION_THRESHOLD = 0.30


def count_totals(session: Session) -> dict[str, int]:
    return {
        "assets": session.query(Asset).count(),
        "contracts": session.query(Contract).count(),
        "renewals": session.query(Renewal).count(),
    }


def group_assets_by_category(session: Session) -> Counter[AssetCategory]:
    rows = session.execute(select(Asset.category, func.count()).group_by(Asset.category)).all()
    return Counter({category: count for category, count in rows})


def group_assets_by_environment(session: Session) -> Counter[Environment]:
    rows = session.execute(select(Asset.environment, func.count()).group_by(Asset.environment)).all()
    return Counter({environment: count for environment, count in rows})


def group_assets_by_lifecycle_status(session: Session) -> Counter[LifecycleStatus]:
    rows = session.execute(select(Asset.lifecycle_status, func.count()).group_by(Asset.lifecycle_status)).all()
    return Counter({status: count for status, count in rows})


def group_contracts_by_type(session: Session) -> Counter[ContractType]:
    rows = session.execute(select(Contract.contract_type, func.count()).group_by(Contract.contract_type)).all()
    return Counter({contract_type: count for contract_type, count in rows})


def group_contracts_by_status(session: Session) -> Counter[ContractStatus]:
    rows = session.execute(select(Contract.status, func.count()).group_by(Contract.status)).all()
    return Counter({status: count for status, count in rows})


def group_renewals_by_status(session: Session) -> Counter[RenewalStatus]:
    rows = session.execute(select(Renewal.status, func.count()).group_by(Renewal.status)).all()
    return Counter({status: count for status, count in rows})


def assets_with_multiple_contracts(session: Session) -> list[Asset]:
    return [asset for asset in session.query(Asset).all() if len(asset.contracts) > 1]


def contracts_with_multiple_renewals(session: Session) -> list[Contract]:
    return [contract for contract in session.query(Contract).all() if len(contract.renewals) > 1]


def high_utilization_assets(session: Session, threshold: float = HIGH_UTILIZATION_THRESHOLD) -> list[Asset]:
    return [
        asset
        for asset in session.query(Asset).all()
        if asset.capacity_total is not None
        and asset.capacity_usable
        and (asset.capacity_utilized / asset.capacity_usable) >= threshold
    ]


def low_utilization_assets(session: Session, threshold: float = LOW_UTILIZATION_THRESHOLD) -> list[Asset]:
    return [
        asset
        for asset in session.query(Asset).all()
        if asset.capacity_total is not None
        and asset.capacity_usable
        and (asset.capacity_utilized / asset.capacity_usable) < threshold
    ]


def upcoming_renewals(session: Session, reference_date: date, within_days: int = 90) -> list[Renewal]:
    return [
        renewal
        for renewal in session.query(Renewal).all()
        if renewal.renewal_due_date is not None
        and 0 <= (renewal.renewal_due_date - reference_date).days <= within_days
    ]


def summarize_dataset(session: Session) -> dict:
    """Everything the Task 3.2 'Database Verification' section asks for, in one call."""
    return {
        "totals": count_totals(session),
        "assets_by_category": dict(group_assets_by_category(session)),
        "assets_by_environment": dict(group_assets_by_environment(session)),
        "assets_by_lifecycle_status": dict(group_assets_by_lifecycle_status(session)),
        "contracts_by_type": dict(group_contracts_by_type(session)),
        "contracts_by_status": dict(group_contracts_by_status(session)),
        "renewals_by_status": dict(group_renewals_by_status(session)),
        "assets_with_multiple_contracts": len(assets_with_multiple_contracts(session)),
        "contracts_with_multiple_renewals": len(contracts_with_multiple_renewals(session)),
        "high_utilization_assets": len(high_utilization_assets(session)),
        "low_utilization_assets": len(low_utilization_assets(session)),
    }
