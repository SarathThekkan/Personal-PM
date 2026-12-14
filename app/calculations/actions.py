"""Action calculations (SRS COMMS-007, AT-009). Pure functions, no database access."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from app.database.models import Action


def is_overdue(due_date: date | None, board_status: str, today: date) -> bool:
    """Open action whose due date is before today. Unknown due dates are never overdue."""
    return due_date is not None and board_status != "Done" and due_date < today


def overdue_actions(actions: Iterable[Action], today: date) -> list[Action]:
    return [
        a for a in actions
        if a.archived_at is None and is_overdue(a.due_date, a.board_status, today)
    ]
