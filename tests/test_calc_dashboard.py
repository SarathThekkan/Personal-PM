from datetime import date, datetime

from app.calculations import dashboard as D


def test_week_start_and_last_weeks():
    assert D.week_start(date(2026, 12, 9)) == date(2026, 12, 7)  # Wednesday -> Monday
    weeks = D.last_weeks(date(2026, 12, 9), 3)
    assert weeks == [date(2026, 11, 23), date(2026, 11, 30), date(2026, 12, 7)]


def test_last_days_and_months_cross_year():
    assert D.last_days(date(2026, 1, 2), 3) == [date(2025, 12, 31), date(2026, 1, 1), date(2026, 1, 2)]
    assert D.last_months(date(2026, 2, 10), 4) == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_counting_ignores_dates_outside_the_window():
    starts = D.last_weeks(date(2026, 12, 9), 2)
    days = [date(2026, 12, 1), datetime(2026, 12, 8, 9), date(2026, 12, 9), date(2026, 1, 1)]
    assert D.count_by_week(days, starts) == [1, 2]
    assert D.count_by_day(days, D.last_days(date(2026, 12, 9), 2)) == [1, 1]


def test_cumulative_until():
    ends = [date(2026, 12, 1), date(2026, 12, 8)]
    assert D.cumulative_until([date(2026, 11, 30), date(2026, 12, 5), date(2027, 1, 1)], ends) == [1, 2]


def test_percent_unknown_is_none_not_zero():
    assert D.percent(1, 3) == 33.3 and D.percent(0, 4) == 0.0
    assert D.percent(0, 0) is None
