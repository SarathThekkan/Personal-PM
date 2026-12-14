"""Personal project health (SRS 5.9). Pure functions, no database access."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from datetime import date, datetime, timedelta


def _as_date(value: date | datetime) -> date:
    return value.date() if isinstance(value, datetime) else value


def last_activity(moments: Iterable[date | datetime | None]) -> date | None:
    """Most recent of session, action, output, decision and manual activity dates."""
    dates = [_as_date(m) for m in moments if m is not None]
    return max(dates) if dates else None


def is_stale(
    status: str, last: date | None, today: date, stale_days: int, fallback: date | None = None
) -> bool:
    """Only Active projects go stale. With no activity, `fallback` (e.g. creation date) is
    used; if nothing is known at all the project is flagged for attention."""
    if status != "Active":
        return False
    reference = last or fallback
    if reference is None:
        return True
    return today - reference > timedelta(days=stale_days)


def time_spent(durations: Iterable[int | None]) -> tuple[int | None, int]:
    """(total minutes of known durations or None if none known, count of sessions with no
    duration). Unknown durations are never treated as zero (SRS 5.8, 5.9)."""
    values = list(durations)
    known = [d for d in values if d is not None]
    missing = len(values) - len(known)
    return (sum(known) if known else None), missing


def sessions_per_tool(tool_names: Iterable[str]) -> dict[str, int]:
    return dict(Counter(tool_names))
