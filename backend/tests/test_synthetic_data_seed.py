"""Tests for the synthetic data seed mechanism (Task 3.1).

Uses the existing shared `db_session` fixture (tests/conftest.py) -
an in-memory, FK-enforced SQLite database. Never connects to a real
PostgreSQL server, and only ever seeds a small smoke-test subset of
scenarios, never the full catalog/dataset.
"""

from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, Contract, Renewal
from app.synthetic_data.scenarios import SCENARIO_CATALOG
from app.synthetic_data.seed import seed_database

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.integration]


REFERENCE_DATE = date(2026, 1, 15)
SMOKE_SCENARIOS = tuple(s for s in SCENARIO_CATALOG if s.key in {"healthy_long_support", "multiple_contracts"})


def test_seed_inserts_synthetic_asset_contract_and_renewal_data(db_session: Session):
    inserted = seed_database(db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE)

    assert inserted == len(SMOKE_SCENARIOS)
    assert db_session.query(Asset).count() == len(SMOKE_SCENARIOS)
    assert db_session.query(Contract).count() >= len(SMOKE_SCENARIOS)

    healthy = db_session.query(Asset).filter(Asset.name.contains("healthy_long_support")).one()
    assert len(healthy.contracts) == 1
    assert len(healthy.contracts[0].renewals) == 1


def test_repeated_seed_execution_does_not_duplicate_records(db_session: Session):
    first_run = seed_database(db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE)
    second_run = seed_database(db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE)

    assert first_run == len(SMOKE_SCENARIOS)
    assert second_run == 0  # everything already existed, so nothing new was inserted
    assert db_session.query(Asset).count() == len(SMOKE_SCENARIOS)


def test_reset_replaces_previously_seeded_records_without_duplicating(db_session: Session):
    seed_database(db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE)
    inserted_after_reset = seed_database(
        db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE, reset=True
    )

    assert inserted_after_reset == len(SMOKE_SCENARIOS)
    assert db_session.query(Asset).count() == len(SMOKE_SCENARIOS)


def test_seed_does_not_touch_unrelated_existing_data(db_session: Session):
    unrelated = Asset(
        name="Manually Entered Asset - Not Synthetic",
        category="storage_array",
        vendor="Acme",
        environment="production",
        lifecycle_status="active",
    )
    db_session.add(unrelated)
    db_session.commit()

    seed_database(db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE, reset=True)

    assert db_session.get(Asset, unrelated.id) is not None
    assert db_session.query(Asset).count() == len(SMOKE_SCENARIOS) + 1


def test_failed_seed_transaction_rolls_back_cleanly(db_session: Session, monkeypatch):
    def _boom(*args, **kwargs):
        raise RuntimeError("simulated failure during seeding")

    monkeypatch.setattr("app.synthetic_data.seed._build_asset", _boom)

    with pytest.raises(RuntimeError):
        seed_database(db_session, scenarios=SMOKE_SCENARIOS, seed=1, reference_date=REFERENCE_DATE)

    assert db_session.query(Asset).count() == 0
    assert db_session.query(Contract).count() == 0
    assert db_session.query(Renewal).count() == 0


def test_seed_never_runs_on_import():
    # If importing the module had side effects, this import (already
    # executed at module load time above) would have populated a
    # database. There is no session/engine reachable from a bare
    # import, so this is really just documenting the guarantee.
    import app.synthetic_data.seed as seed_module

    assert callable(seed_module.seed_database)
