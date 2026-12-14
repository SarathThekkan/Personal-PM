"""Date bucketing and ratios for the dashboards. Pure functions."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, timedelta


def as_date(value: date | datetime) -> date:
    return value.date() if isinstance(value, datetime) else value


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def last_weeks(today: date, count: int) -> list[date]:
    """Monday of each of the last `count` weeks, oldest first, ending with the current week."""
    first = week_start(today) - timedelta(weeks=count - 1)
    return [first + timedelta(weeks=i) for i in range(count)]


def last_days(today: date, count: int) -> list[date]:
    return [today - timedelta(days=count - 1 - i) for i in range(count)]


def last_months(today: date, count: int) -> list[str]:
    """'YYYY-MM' keys of the last `count` months, oldest first."""
    year, month = today.year, today.month
    keys = []
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return keys[::-1]


def count_by_week(days: Iterable[date | datetime], starts: list[date]) -> list[int]:
    counts = dict.fromkeys(starts, 0)
    for d in days:
        key = week_start(as_date(d))
        if key in counts:
            counts[key] += 1
    return [counts[s] for s in starts]


def count_by_day(days: Iterable[date | datetime], buckets: list[date]) -> list[int]:
    counts = dict.fromkeys(buckets, 0)
    for d in days:
        key = as_date(d)
        if key in counts:
            counts[key] += 1
    return [counts[b] for b in buckets]


def cumulative_until(days: Iterable[date | datetime], ends: list[date]) -> list[int]:
    """For each end date, how many of `days` are on or before it."""
    items = [as_date(d) for d in days]
    return [sum(1 for d in items if d <= end) for end in ends]


def percent(part: int, whole: int) -> float | None:
    """Percentage rounded to one decimal; None when there is nothing to divide by (unknown, not 0)."""
    return None if whole <= 0 else round(100.0 * part / whole, 1)
