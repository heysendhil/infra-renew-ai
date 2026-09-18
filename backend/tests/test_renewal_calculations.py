"""Tests for renewal timing calculations (Task 8.1) - pure functions, no DB."""

from datetime import date

from app.tools.renewal_calculations import compute_notice_deadline, days_to_expiry, renewal_window

import pytest

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.unit]



def test_days_to_expiry_future_date():
    assert days_to_expiry(date(2026, 2, 1), date(2026, 1, 1)) == 31


def test_days_to_expiry_past_date_is_negative():
    assert days_to_expiry(date(2026, 1, 1), date(2026, 2, 1)) == -31


def test_days_to_expiry_same_day_is_zero():
    assert days_to_expiry(date(2026, 1, 1), date(2026, 1, 1)) == 0


def test_compute_notice_deadline():
    assert compute_notice_deadline(date(2026, 6, 1), 30) == date(2026, 5, 2)


def test_renewal_window_urgent_bucket():
    assert renewal_window(0) == "<30 days"
    assert renewal_window(15) == "<30 days"


def test_renewal_window_boundary_at_30_is_inclusive_in_urgent_bucket():
    assert renewal_window(30) == "<30 days"


def test_renewal_window_high_bucket():
    assert renewal_window(31) == "31-60 days"
    assert renewal_window(60) == "31-60 days"


def test_renewal_window_medium_bucket():
    assert renewal_window(61) == "61-120 days"
    assert renewal_window(120) == "61-120 days"


def test_renewal_window_low_bucket():
    assert renewal_window(121) == ">120 days"
    assert renewal_window(1000) == ">120 days"


def test_renewal_window_expired_is_a_distinct_bucket():
    assert renewal_window(-1) == "expired"
    assert renewal_window(-100) == "expired"


def test_renewal_window_configurable_boundaries():
    # "Configurable risk windows" (Task 8.2) - a wider urgent window
    # changes the classification for the same days_remaining value.
    assert renewal_window(45, boundaries=(50, 90, 180)) == "<30 days"
    assert renewal_window(45) == "31-60 days"  # default boundaries


def test_calculations_are_deterministic():
    assert days_to_expiry(date(2026, 3, 1), date(2026, 1, 1)) == days_to_expiry(date(2026, 3, 1), date(2026, 1, 1))
    assert renewal_window(45) == renewal_window(45)
