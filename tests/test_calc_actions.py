from datetime import date

from app.calculations.actions import is_overdue, overdue_actions
from app.database.models import Action

TODAY = date(2026, 12, 9)


def mk(**kw) -> Action:
    return Action(project_id=1, business_id="ACT-0001", title="t", **kw)


def test_overdue_rules():  # AT-009
    assert is_overdue(date(2026, 12, 8), "Next", TODAY)
    assert not is_overdue(date(2026, 12, 9), "Next", TODAY)  # due today is not overdue
    assert not is_overdue(date(2026, 12, 10), "Backlog", TODAY)
    assert not is_overdue(None, "Next", TODAY)  # unknown due date: never overdue
    assert not is_overdue(date(2026, 1, 1), "Done", TODAY)


def test_overdue_actions_skips_done_and_archived():
    from datetime import datetime
    a = mk(due_date=date(2026, 12, 1), board_status="In progress")
    b = mk(due_date=date(2026, 12, 1), board_status="Done")
    c = mk(due_date=date(2026, 12, 1), board_status="Next", archived_at=datetime(2026, 12, 2))
    d = mk(due_date=date(2027, 1, 1), board_status="Next")
    assert overdue_actions([a, b, c, d], TODAY) == [a]
