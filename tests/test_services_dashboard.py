from datetime import date, datetime, timedelta

import pytest

from app.services import dashboard as D
from app.services import projects as P
from app.services import registers as R

TODAY = date(2026, 12, 9)  # a Wednesday; current week starts 2026-12-07


@pytest.fixture
def world(session):
    a = P.create_project(session, name="A", status="Active")
    b = P.create_project(session, name="B", status="Active")
    c = P.create_project(session, name="C", status="Paused")
    arch = P.create_project(session, name="Archived", status="Active")
    P.archive_project(session, arch.id)
    for p in (a, b, c, arch):
        p.created_at = datetime(2026, 10, 1)
    claude = R.create_tool(session, "Claude", monthly_cost=20)
    gpt = R.create_tool(session, "GPT")
    R.create_session(session, a.id, date(2026, 12, 8), claude.id, "s1", duration_minutes=30)
    R.create_session(session, a.id, date(2026, 12, 9), claude.id, "s2")
    R.create_session(session, b.id, date(2026, 12, 2), gpt.id, "s3", duration_minutes=15)
    R.create_session(session, arch.id, date(2026, 12, 8), gpt.id, "archived project")
    R.create_session(session, a.id, date(2026, 6, 1), claude.id, "too old")
    return a, b, c, arch, claude


def test_status_counts_exclude_archived(session, world):
    assert D.project_status_counts(session) == {"Active": 2, "Paused": 1}


def test_action_flow_done_per_day_and_burnup(session, world):
    a, b, *_ = world
    x = R.create_action(session, a.id, "x", board_status="Next")
    y = R.create_action(session, a.id, "y", board_status="Done")
    z = R.create_action(session, b.id, "z", board_status="Done")
    for act, created, done in ((x, datetime(2026, 11, 25), None), (y, datetime(2026, 11, 25),
                                datetime(2026, 12, 8, 10)), (z, datetime(2026, 12, 8), datetime(2026, 12, 9, 9))):
        act.created_at, act.completed_at = created, done
    flow = D.action_flow(session)
    assert flow == {"Backlog": 0, "Next": 1, "In progress": 0, "Blocked": 0, "Done": 2}
    days, counts = D.done_per_day(session, TODAY, days=3)
    assert days[-1] == TODAY and counts == [0, 1, 1]
    periods, done, scope = D.burnup(session, TODAY, weeks=2)
    assert periods == ["30 Nov", "07 Dec"]
    assert (done, scope) == ([0, 2], [2, 3])
    assert D.action_flow(session, project_id=b.id)["Done"] == 1


def test_due_soon_and_overdue(session, world):
    a, *_ = world
    R.create_action(session, a.id, "late", due_date=date(2026, 12, 1))
    R.create_action(session, a.id, "later", due_date=date(2026, 12, 12))
    R.create_action(session, a.id, "far", due_date=date(2027, 1, 1))
    R.create_action(session, a.id, "done late", due_date=date(2026, 12, 1), board_status="Done")
    R.create_action(session, a.id, "no date")
    due = D.due_soon_and_overdue(session, TODAY)
    assert [x.title for x in due.overdue] == ["late"]
    assert [x.title for x in due.due_soon] == ["later"]
    assert due.project_names == {a.id: "A"}


def test_portfolio_kpis(session, world):
    a, b, *_ = world
    R.create_action(session, b.id, "late", due_date=date(2026, 12, 1))
    R.create_output(session, a.id, "report")
    k = D.portfolio_kpis(session, TODAY, stale_days=14)
    assert k.active == 2 and k.stale == 0 and k.overdue_actions == 1
    assert k.on_track_pct == 50.0  # A fine, B has an overdue action


def test_portfolio_kpis_with_no_projects_are_unknown(session):
    k = D.portfolio_kpis(session, TODAY, 14)
    assert (k.active, k.on_track_pct) == (0, None)


def test_cockpit_kpis(session, world):
    a, *_ = world
    R.create_action(session, a.id, "d", board_status="Done")
    R.create_action(session, a.id, "o")
    from app.services import milestones as M
    M.create_milestone(session, a.id, "m1", status="Achieved")
    M.create_milestone(session, a.id, "m2")
    k = D.cockpit_kpis(session, a.id, TODAY, 14)
    assert (k.actions_done, k.actions_total, k.actions_done_pct) == (1, 2, 50.0)
    assert (k.milestones_achieved, k.milestones_total) == (1, 2)
    assert (k.open_actions, k.overdue_actions, k.due_soon) == (1, 0, 0)
    assert k.last_activity is not None
    empty = P.create_project(session, name="empty")
    e = D.cockpit_kpis(session, empty.id, TODAY, 14)
    assert e.actions_done_pct is None and e.open_actions == 0


def test_portfolio_kpis_count_due_soon_and_milestones(session, world):
    from app.services import milestones as M
    a, b, *_ = world
    R.create_action(session, a.id, "soon", due_date=date(2026, 12, 12))
    R.create_action(session, a.id, "far", due_date=date(2027, 1, 1))
    M.create_milestone(session, a.id, "m1", status="Achieved")
    M.create_milestone(session, b.id, "m2")
    k = D.portfolio_kpis(session, TODAY, 14)
    assert (k.due_soon, k.milestones_achieved, k.milestones_total) == (1, 1, 2)


def test_project_progress_is_active_projects_and_unknown_without_actions(session, world):
    a, *_ = world
    R.create_action(session, a.id, "d", board_status="Done")
    R.create_action(session, a.id, "o")
    assert D.project_progress(session) == [("A", 50.0), ("B", None)]


def test_upcoming_milestones_are_open_dated_and_soonest_first(session, world):
    from app.services import milestones as M
    a, b, _c, arch, _ = world
    M.create_milestone(session, a.id, "later", target_date=date(2027, 1, 1))
    M.create_milestone(session, b.id, "late", target_date=date(2026, 12, 1))
    M.create_milestone(session, a.id, "done", target_date=date(2026, 12, 2), status="Achieved")
    M.create_milestone(session, a.id, "undated")
    M.create_milestone(session, arch.id, "hidden", target_date=date(2026, 12, 3))
    got = D.upcoming_milestones(session)
    assert [(m.name, project) for m, project in got] == [("late", "B"), ("later", "A")]
    assert [m.name for m, _ in D.upcoming_milestones(session, project_id=a.id)] == ["later"]
    assert len(D.upcoming_milestones(session, limit=1)) == 1


def test_recent_notes_mix_decisions_and_lessons_newest_first(session, world):
    a, b, *_ = world
    d = R.create_decision(session, a.id, "Use SQLite", decided_on=date(2026, 12, 3))
    lesson = R.create_lesson(session, b.id, "Test first")
    lesson.created_at = datetime(2026, 12, 5)
    old = R.create_lesson(session, a.id, "Old")
    old.created_at = datetime(2026, 11, 1)
    notes = D.recent_notes(session, limit=2)
    assert [(n.day, n.kind, n.project, n.text) for n in notes] == [
        (date(2026, 12, 5), "Lesson", "B", "Test first"),
        (date(2026, 12, 3), "Decision", "A", "Use SQLite")]
    assert d and [n.text for n in D.recent_notes(session, project_id=a.id)] == ["Use SQLite", "Old"]


def test_recent_notes_put_the_latest_entry_of_a_day_first(session, world):
    a, *_ = world
    for i in range(3):
        d = R.create_decision(session, a.id, f"d{i}", decided_on=TODAY)
        d.created_at = datetime(2026, 12, 9, 8 + i)
    lesson = R.create_lesson(session, a.id, "newest", recorded_on=TODAY)
    lesson.created_at = datetime(2026, 12, 9, 15)
    assert [n.text for n in D.recent_notes(session, project_id=a.id, limit=2)] == ["newest", "d2"]


def test_burnup_counts_an_action_in_scope_from_the_day_it_was_done(session):
    """An action imported after it was finished must not make done exceed scope."""
    pid = P.create_project(session, name="late import").id
    today = date.today()
    R.create_action(session, pid, "old", board_status="Done", completed_on=today - timedelta(days=14))
    _, done, scope = D.burnup(session, today, weeks=4, project_id=pid)
    assert done == scope and done[-1] == 1 and done[1] == 1
