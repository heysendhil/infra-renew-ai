"""Database seeding for synthetic InfraRenew AI data.

Explicit-only: nothing in this module runs on import, and importing
it never touches a database. Call `seed_database()` yourself, or run
this module directly from `backend/`:

    .venv/bin/python -m app.synthetic_data.seed              # seed (skip existing)
    .venv/bin/python -m app.synthetic_data.seed --reset       # wipe + reseed
    .venv/bin/python -m app.synthetic_data.seed --seed 99     # different RNG seed

Idempotency: each generated Asset's `name` is fully deterministic
(built from its scenario key - see generator.py), so a repeat run
looks up existing rows by that exact name set and skips anything
already present, rather than duplicating it. `--reset` deletes
exactly the rows this seeder would have created (matched by that same
deterministic name set, never a broader match) in FK-safe order
(Renewals, then Contracts, then Assets) before reseeding - it never
touches any other data, so it cannot delete unrelated production
records.
"""

import argparse
import logging
from collections.abc import Sequence
from datetime import date

from sqlalchemy.orm import Session

from app.db.models import Asset, Contract, Renewal
from app.db.session import SessionLocal
from app.synthetic_data.generator import GeneratedAsset, generate_dataset
from app.synthetic_data.reference_date import get_data_reference_date
from app.synthetic_data.scenarios import SCENARIO_CATALOG, ScenarioSpec
from app.synthetic_data.verification import summarize_dataset

logger = logging.getLogger(__name__)


def _delete_existing_synthetic_records(session: Session, dataset: Sequence[GeneratedAsset]) -> int:
    """Delete exactly the Asset/Contract/Renewal rows this dataset would create, if present."""
    names = [generated.name for generated in dataset]
    existing_assets = session.query(Asset).filter(Asset.name.in_(names)).all()

    for asset in existing_assets:
        for contract in list(asset.contracts):
            for renewal in list(contract.renewals):
                session.delete(renewal)
            session.delete(contract)
        session.delete(asset)

    return len(existing_assets)


def _build_asset(generated: GeneratedAsset) -> Asset:
    """Convert one GeneratedAsset (+ its Contracts/Renewals) into unpersisted ORM objects."""
    asset = Asset(
        name=generated.name,
        category=generated.category,
        vendor=generated.vendor,
        model=generated.model,
        serial_number=generated.serial_number,
        environment=generated.environment,
        location=generated.location,
        lifecycle_status=generated.lifecycle_status,
        active_status=generated.active_status,
        support_end_date=generated.support_end_date,
        capacity_total=generated.capacity_total,
        capacity_unit=generated.capacity_unit,
        capacity_usable=generated.capacity_usable,
        capacity_utilized=generated.capacity_utilized,
        purchase_cost=generated.purchase_cost,
        annual_support_cost=generated.annual_support_cost,
        currency=generated.currency,
    )

    for generated_contract in generated.contracts:
        contract = Contract(
            contract_number=generated_contract.contract_number,
            name=generated_contract.name,
            contract_type=generated_contract.contract_type,
            asset=asset,
            vendor_name=generated_contract.vendor_name,
            start_date=generated_contract.start_date,
            end_date=generated_contract.end_date,
            notice_period_days=generated_contract.notice_period_days,
            auto_renewal=generated_contract.auto_renewal,
            status=generated_contract.status,
            contract_value=generated_contract.contract_value,
            recurring_cost=generated_contract.recurring_cost,
            currency=generated_contract.currency,
        )

        for generated_renewal in generated_contract.renewals:
            Renewal(
                renewal_reference=generated_renewal.renewal_reference,
                contract=contract,
                renewal_due_date=generated_renewal.renewal_due_date,
                notice_deadline=generated_renewal.notice_deadline,
                current_cost=generated_renewal.current_cost,
                proposed_cost=generated_renewal.proposed_cost,
                currency=generated_renewal.currency,
                status=generated_renewal.status,
            )

    return asset


def seed_database(
    session: Session,
    *,
    scenarios: Sequence[ScenarioSpec] = SCENARIO_CATALOG,
    seed: int = 1,
    reference_date: date | None = None,
    reset: bool = False,
) -> int:
    """Generate and persist synthetic Asset/Contract/Renewal data.

    Returns the number of Assets actually inserted (skipped/existing
    assets are not counted). Commits once on success; on any failure,
    rolls back and re-raises, leaving the database unchanged.
    """
    reference_date = reference_date or get_data_reference_date()
    dataset = generate_dataset(tuple(scenarios), seed=seed, reference_date=reference_date)

    try:
        if reset:
            deleted = _delete_existing_synthetic_records(session, dataset)
            # The session is autoflush=False (see app.db.session /
            # tests/conftest.py), so without an explicit flush here the
            # existence check below would still see the pending-deleted
            # rows and wrongly skip reinserting them.
            session.flush()
            logger.info("Removed %d previously-seeded synthetic asset(s) before reseeding.", deleted)

        existing_names = {
            name
            for (name,) in session.query(Asset.name).filter(
                Asset.name.in_([generated.name for generated in dataset])
            )
        }

        inserted = 0
        for generated in dataset:
            if generated.name in existing_names:
                logger.info("Skipping already-seeded asset %r.", generated.name)
                continue
            session.add(_build_asset(generated))
            inserted += 1

        session.commit()
        return inserted
    except Exception:
        session.rollback()
        raise


def _main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    parser = argparse.ArgumentParser(
        description="Seed InfraRenew AI's synthetic development dataset (Task 3.2: full SCENARIO_CATALOG)."
    )
    parser.add_argument("--seed", type=int, default=1, help="RNG seed controlling generated numeric magnitudes.")
    parser.add_argument("--reset", action="store_true", help="Delete previously-seeded synthetic records first.")
    args = parser.parse_args()

    reference_date = get_data_reference_date()
    total_scenarios = len(SCENARIO_CATALOG)

    logger.info(
        "Seeding InfraRenew AI synthetic dataset: seed=%d, reference_date=%s, reset=%s, scenarios=%d",
        args.seed,
        reference_date,
        args.reset,
        total_scenarios,
    )

    # Never logs DATABASE_URL / connection details - those may contain
    # a password, even in local development.
    session = SessionLocal()
    try:
        inserted = seed_database(session, seed=args.seed, reference_date=reference_date, reset=args.reset)
        skipped = total_scenarios - inserted
        summary = summarize_dataset(session)
        logger.info(
            "Seed complete: %d asset(s) inserted, %d already present and skipped.",
            inserted,
            skipped,
        )
        logger.info(
            "Database now holds: %d assets, %d contracts, %d renewals.",
            summary["totals"]["assets"],
            summary["totals"]["contracts"],
            summary["totals"]["renewals"],
        )
    finally:
        session.close()


if __name__ == "__main__":
    _main()
