"""Synthetic (non-production) data generation and seeding for InfraRenew AI.

Layered by responsibility:

- reference_date.py : the deterministic "as of" date scenarios are computed against
- reference_data.py : static synthetic reference lists (vendor names, capacity/cost ranges)
- scenarios.py       : declarative ScenarioSpec definitions - "what kind of record is this"
- generator.py       : pure, deterministic functions turning a ScenarioSpec into in-memory
                        GeneratedAsset/Contract/Renewal records (no database access)
- seed.py            : persists generated records via the existing SQLAlchemy session
                        foundation (app.db.session), idempotently

Nothing in this package runs on import. Seeding is only ever triggered
explicitly - see seed.py's `seed_database()` and its `__main__` CLI block.
"""
