"""Task 24.3 — a fresh Docker Compose Postgres container has no
tables at all otherwise (no Alembic/migration tool is an authorized V1
technology - see app/main.py). `CREATE_TABLES_ON_STARTUP=true` (set by
Docker Compose for the backend service only) makes `app.main` call
`Base.metadata.create_all(bind=engine)` once at import time.

Each test here runs `app.main`'s import in a genuinely separate
Python subprocess (not `importlib.reload`) - `app.db.session.engine`
is a module-level singleton bound to `DATABASE_URL` at first import,
so only a fresh process can change which database it targets. This
also matches how a real container actually starts: a brand-new
process, not a reloaded module.
"""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.integration]

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _import_app_main_in_subprocess(db_path: Path, *, create_tables_on_startup: bool) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["DATABASE_URL"] = f"sqlite:///{db_path}"
    env["CREATE_TABLES_ON_STARTUP"] = "true" if create_tables_on_startup else "false"
    return subprocess.run(
        [sys.executable, "-c", "import app.main"],
        cwd=BACKEND_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_create_tables_on_startup_true_genuinely_creates_real_tables(tmp_path):
    db_path = tmp_path / "startup_on.db"

    result = _import_app_main_in_subprocess(db_path, create_tables_on_startup=True)

    assert result.returncode == 0, result.stderr
    assert db_path.exists()
    conn = sqlite3.connect(db_path)
    try:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()
    # The real ORM entities (app/db/models/) - confirms Base.metadata
    # genuinely registered and created them, not an empty database.
    assert {"assets", "contracts", "renewals"} <= tables


def test_create_tables_on_startup_false_never_touches_the_database(tmp_path):
    db_path = tmp_path / "startup_off.db"

    result = _import_app_main_in_subprocess(db_path, create_tables_on_startup=False)

    assert result.returncode == 0, result.stderr
    # No connection was ever attempted - SQLite lazily creates its file
    # on first real access, so its continued absence is direct proof
    # create_all() (and therefore any DB access) never ran. This is
    # the exact behavior that keeps `pytest` itself safe: every test
    # imports app.main, and this flag defaults off.
    assert not db_path.exists()


def test_default_env_with_no_create_tables_on_startup_var_set_is_the_off_behavior(tmp_path):
    db_path = tmp_path / "startup_default.db"
    env = dict(os.environ)
    env.pop("CREATE_TABLES_ON_STARTUP", None)
    env["DATABASE_URL"] = f"sqlite:///{db_path}"

    result = subprocess.run(
        [sys.executable, "-c", "import app.main"],
        cwd=BACKEND_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert not db_path.exists()
