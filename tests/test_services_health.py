from datetime import date, datetime

import pytest

from app.services import health as H
from app.services import projects as P
from app.services import registers as R
from app.services.errors import ValidationError

TODAY = date(2026, 12, 20)


def test_completed_requires_definition_of_done(session):  # AT-022
    p = P.create_project(session, name="a", status="Active")
    with pytest.raises(ValidationError, match="definition of done"):
        P.update_project(session, p.id, status="Completed")
    with pytest.raises(ValidationError):
        P.update_project(session, p.id, status="Completed", definition_of_done="  ")
    P.update_project(session, p.id, status="Completed", definition_of_done="Shipped v1")
    assert p.status == "Completed"
    # once recorded, later status changes need no extra input
    P.update_project(session, p.id, status="Active")
    P.update_project(session, p.id, status="Completed")


def test_create_directly_completed_needs_done(session):
    with pytest.raises(ValidationError):
        P.create_project(session, name="x", status="Completed")


def test_stale_flag_from_database(session):  # AT-019
    active = P.create_project(session, name="a", status="Active")
    paused = P.create_project(session, name="b", status="Paused")
    for p in (active, paused):
        p.created_at = datetime(2026, 11, 1)
    tool = R.create_tool(session, "T")
    R.create_session(session, active.id, date(2026, 12, 1), tool.id, "old")
    R.create_session(session, paused.id, date(2026, 12, 1), tool.id, "old")
    assert H.project_health(session, active, TODAY, 14).stale
    assert not H.project_health(session, paused, TODAY, 14).stale
    # a recent action revives the active project
    a = R.create_action(session, active.id, "x")
    a.updated_at = datetime(2026, 12, 18)
    assert not H.project_health(session, active, TODAY, 14).stale


def test_health_metrics(session):
    p = P.create_project(session, name="a", status="Active")
    t1, t2 = R.create_tool(session, "A"), R.create_tool(session, "B")
    R.create_session(session, p.id, date(2026, 12, 19), t1.id, "x", duration_minutes=30)
    R.create_session(session, p.id, date(2026, 12, 18), t1.id, "y")
    R.create_session(session, p.id, date(2026, 12, 17), t2.id, "z", duration_minutes=15)
    R.create_action(session, p.id, "late", due_date=date(2026, 12, 1))
    R.create_action(session, p.id, "done", board_status="Done")
    h = H.project_health(session, p, TODAY, 14)
    assert (h.minutes_spent, h.sessions_without_duration) == (45, 1)
    assert h.sessions_per_tool == {"A": 2, "B": 1}
    assert (h.open_actions, h.overdue_actions) == (1, 1)


def test_no_sessions_means_unknown_time(session):
    p = P.create_project(session, name="a")
    h = H.project_health(session, p, TODAY, 14)
    assert h.minutes_spent is None and h.sessions_without_duration == 0


def test_unreviewed_outputs_listed_for_closure(session):
    p = P.create_project(session, name="a")
    R.create_output(session, p.id, "one")
    o2 = R.create_output(session, p.id, "two")
    R.update_output(session, o2.id, verification_status="Tested")
    assert [o.title for o in H.unreviewed_outputs(session, p.id)] == ["one"]
