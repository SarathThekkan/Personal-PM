from datetime import date, datetime

from app.calculations.health import (
    is_stale,
    last_activity,
    sessions_per_tool,
    time_spent,
)

TODAY = date(2026, 12, 20)


def test_last_activity_is_most_recent_source():
    got = last_activity([date(2026, 12, 1), datetime(2026, 12, 5, 10), None, date(2026, 12, 3)])
    assert got == date(2026, 12, 5)
    assert last_activity([None, None]) is None
    assert last_activity([]) is None


def test_stale_active_after_14_days():  # AT-019
    assert is_stale("Active", date(2026, 12, 5), TODAY, 14)  # 15 days
    assert not is_stale("Active", date(2026, 12, 6), TODAY, 14)  # exactly 14 days
    assert not is_stale("Active", date(2026, 12, 19), TODAY, 14)


def test_paused_and_other_statuses_never_stale():
    for status in ("Paused", "Idea", "Planned", "Blocked", "Completed", "Abandoned"):
        assert not is_stale(status, date(2020, 1, 1), TODAY, 14)


def test_active_without_any_activity_uses_fallback_date():
    assert is_stale("Active", None, TODAY, 14, fallback=date(2026, 1, 1))
    assert not is_stale("Active", None, TODAY, 14, fallback=date(2026, 12, 19))
    assert is_stale("Active", None, TODAY, 14)  # nothing known at all: flag for attention


def test_time_spent_reports_incomplete_not_zero():
    total, missing = time_spent([30, None, 15, None])
    assert (total, missing) == (45, 2)
    assert time_spent([None]) == (None, 1)  # unknown, not 0 (SRS 5.8)
    assert time_spent([]) == (None, 0)


def test_sessions_per_tool():
    assert sessions_per_tool(["A", "B", "A"]) == {"A": 2, "B": 1}
