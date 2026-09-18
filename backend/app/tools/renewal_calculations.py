"""Renewal timing calculations (Task 8.1) - pure, deterministic date math.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 8, Task 8.1:
    "Implement deterministic: days_to_expiry, notice_deadline, renewal_window"

These are plain functions with no database access - they take dates
as input and return computed values, so they can be used both to
independently verify data already stored on a Renewal record and to
compute values for a Contract that has no Renewal record yet.

Design decisions (labeled explicitly - the master file names three
functions but does not specify exact bucket-boundary semantics):
- The four risk-window labels from Task 8.2 ("<30 days", "31-60 days",
  "61-120 days", ">120 days") leave the exact boundary at 30 days
  ambiguous (it satisfies neither "<30" nor "31-60" literally). This
  implementation treats the lower bucket as inclusive: 0-30 days ->
  "<30 days". This is documented here, not silently assumed.
- A negative days_to_expiry (the expiry date is in the past) is
  reported as a distinct "expired" bucket rather than folded into
  "<30 days" - conflating "expires soon" with "already expired" would
  be misleading for a monitoring agent.
- `renewal_window()` accepts a `boundaries` parameter (default
  `(30, 60, 120)`), satisfying Task 8.2's "configurable risk windows"
  requirement at the calculation layer.
"""

from datetime import date, timedelta

DEFAULT_RISK_WINDOW_BOUNDARIES = (30, 60, 120)


def days_to_expiry(expiry_date: date, reference_date: date) -> int:
    """Whole days from `reference_date` to `expiry_date`. Negative if already past."""
    return (expiry_date - reference_date).days


def compute_notice_deadline(expiry_date: date, notice_period_days: int) -> date:
    """The latest date notice must be given, given an expiry date and a notice period."""
    return expiry_date - timedelta(days=notice_period_days)


def renewal_window(days_remaining: int, *, boundaries: tuple[int, int, int] = DEFAULT_RISK_WINDOW_BOUNDARIES) -> str:
    """Classify `days_remaining` into a risk window label.

    Boundaries are configurable (Task 8.2's "configurable risk
    windows"); the default matches the master file's four named
    windows exactly, with the lower bucket treated as inclusive of
    its boundary day (see module docstring).
    """
    urgent, high, medium = boundaries
    if days_remaining < 0:
        return "expired"
    if days_remaining <= urgent:
        return "<30 days"
    if days_remaining <= high:
        return "31-60 days"
    if days_remaining <= medium:
        return "61-120 days"
    return ">120 days"
