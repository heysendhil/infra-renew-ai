"""Deterministic reference date for synthetic data generation.

Scenario offsets ("renewal due in 15 days", "support expired 30 days
ago") are computed relative to this date, never `date.today()`, so
generated data - and any tests built on it - stay stable no matter
when the generator or seed command actually runs.

Follows the same env-var-with-a-documented-default style as
`app.config.Settings`, but is kept out of that class deliberately:
this value is meaningless to the running application (FastAPI,
`/health`, ...) and only matters to synthetic data generation.
"""

import os
from datetime import date

_DEFAULT_DATA_REFERENCE_DATE = date(2026, 1, 15)


def get_data_reference_date() -> date:
    """Return the fixed "as of" date synthetic scenarios are computed against.

    Override with the `DATA_REFERENCE_DATE` env var (ISO `YYYY-MM-DD`)
    to regenerate a dataset anchored to a different point in time;
    otherwise a fixed, documented default is used.
    """
    raw = os.getenv("DATA_REFERENCE_DATE")
    if raw:
        return date.fromisoformat(raw)
    return _DEFAULT_DATA_REFERENCE_DATE
