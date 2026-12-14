from datetime import date, datetime

import pytest

from app.services import dashboard as D
from app.services import projects as P
from app.services import registers as R
from app.services import spend as S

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


def test_sessions_per_week_by_tool(session, world):
    ws = D.sessions_per_week(session, TODAY, weeks=3)
    assert ws.periods == ["23 Nov", "30 Nov", "07 Dec"]
    assert ws.series == {"Claude": [0, 0, 2], "GPT": [0, 1, 0]}  # archived project and old excluded
    assert list(ws.series) == ["Claude", "GPT"]  # busiest first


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


def test_spend_by_month_keeps_unknown_as_none(session, world):
    a, *_rest, _claude = world
    S.add_usage_cost(session, a.id, "2026-12", 10)
    S.set_budget(session, None, 50)
    sm = D.spend_by_month(session, TODAY, months=3)
    assert sm.months == ["2026-10", "2026-11", "2026-12"]
    assert sm.values[:2] == [20.0, 20.0]  # unallocated subscription counts at portfolio level
    assert sm.values[2] == 30.0 and sm.budget == 50
    one = D.spend_by_month(session, TODAY, months=2, project_id=a.id)
    assert one.values == [None, 10.0] and one.budget is None  # nothing recorded = unknown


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


def test_outputs_and_time_logged(session, world):
    a, *_ = world
    o = R.create_output(session, a.id, "report")
    R.create_output(session, a.id, "other")
    R.update_output(session, o.id, verification_status="Tested")
    assert D.outputs_by_verification(session)["Not reviewed"] == 1
    assert D.outputs_by_verification(session)["Tested"] == 1
    assert D.time_logged(session) == (45, 2)  # s1 30 + s3 15; s2 and the June session have no duration
    assert D.time_logged(session, project_id=a.id, since=date(2026, 12, 1)) == (30, 1)


def test_time_logged_all_unknown_is_none(session):
    p = P.create_project(session, name="p")
    t = R.create_tool(session, "T")
    R.create_session(session, p.id, TODAY, t.id, "x")
    assert D.time_logged(session) == (None, 1)


def test_portfolio_kpis(session, world):
    a, b, *_ = world
    R.create_action(session, b.id, "late", due_date=date(2026, 12, 1))
    R.create_output(session, a.id, "report")
    k = D.portfolio_kpis(session, TODAY, stale_days=14)
    assert k.active == 2 and k.stale == 0 and k.overdue_actions == 1
    assert k.on_track_pct == 50.0  # A fine, B has an overdue action
    assert k.outputs_to_review == 1
    assert k.month_spend == 20.0 and k.month_budget is None


def test_portfolio_kpis_with_no_projects_are_unknown(session):
    k = D.portfolio_kpis(session, TODAY, 14)
    assert (k.active, k.on_track_pct, k.month_spend) == (0, None, None)


def test_cockpit_kpis(session, world):
    a, *_ = world
    R.create_action(session, a.id, "d", board_status="Done")
    R.create_action(session, a.id, "o")
    from app.services import milestones as M
    M.create_milestone(session, a.id, "m1", status="Achieved")
    M.create_milestone(session, a.id, "m2")
    S.set_budget(session, a.id, 100)
    k = D.cockpit_kpis(session, a.id, TODAY, 14)
    assert (k.actions_done, k.actions_total, k.actions_done_pct) == (1, 2, 50.0)
    assert (k.milestones_achieved, k.milestones_total) == (1, 2)
    assert k.minutes_logged == 30 and k.sessions_without_duration == 2  # s2 and the June session
    assert k.month_budget == 100 and k.last_activity is not None
    empty = P.create_project(session, name="empty")
    e = D.cockpit_kpis(session, empty.id, TODAY, 14)
    assert e.actions_done_pct is None and e.minutes_logged is None and e.month_spend is None


def test_spend_by_tool(session):
    p = P.create_project(session, name="p")
    claude = R.create_tool(session, "Claude", monthly_cost=20)
    api = R.create_tool(session, "API")
    R.create_tool(session, "Free")
    S.add_usage_cost(session, p.id, "2026-12", 5, tool_id=api.id)
    S.add_usage_cost(session, p.id, "2026-12", 3, tool_id=claude.id)
    S.add_usage_cost(session, p.id, "2026-12", 2)
    S.add_usage_cost(session, p.id, "2026-11", 99, tool_id=api.id)
    assert D.spend_by_tool(session, "2026-12") == {"Claude": 23.0, "API": 5.0, "No tool": 2.0}
    assert D.spend_by_tool(session, "2020-01") == {"Claude": 20.0}


def test_sessions_by_day_and_tool():
    rows = [{"Tool": "B", "Date": date(2026, 12, 2)}, {"Tool": "A", "Date": date(2026, 12, 1)},
            {"Tool": "A", "Date": date(2026, 12, 2)}, {"Tool": "A", "Date": date(2027, 1, 1)}]
    days, series = D.sessions_by_day_and_tool(rows, date(2026, 12, 1), date(2026, 12, 3))
    assert days == ["01 Dec", "02 Dec", "03 Dec"]
    assert series == {"A": [1, 1, 0], "B": [0, 1, 0]}
