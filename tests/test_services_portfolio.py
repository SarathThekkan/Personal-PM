from datetime import date, datetime

from app.services import portfolio as PF
from app.services import projects as P
from app.services import registers as R

TODAY = date(2026, 12, 20)


def test_portfolio_rows_filters_and_stale(session):
    a = P.create_project(session, name="a", status="Active", category="ai")
    b = P.create_project(session, name="b", status="Paused", category="hobby")
    t1, t2 = R.create_tool(session, "Claude"), R.create_tool(session, "Gemini")
    R.create_session(session, a.id, date(2026, 11, 1), t1.id, "x")
    R.create_session(session, a.id, date(2026, 11, 2), t1.id, "y")
    R.create_session(session, a.id, date(2026, 11, 3), t2.id, "z")
    R.set_project_tool(session, b.id, t2.id, "image gen")
    late = R.create_action(session, a.id, "late", due_date=date(2026, 12, 1))
    late.updated_at = datetime(2026, 11, 4)
    for p in (a, b):
        p.created_at = p.created_at.replace(year=2026, month=10)

    rows = PF.portfolio_rows(session, TODAY, 14)
    assert [r.project.name for r in rows] == ["a", "b"]
    ra, rb = rows
    assert ra.stale and not rb.stale
    assert ra.tools == ["Claude", "Gemini"]  # most used first
    assert rb.tools == ["Gemini"]
    assert (ra.open_actions, ra.overdue_actions) == (1, 1)
    assert ra.last_activity == date(2026, 11, 4)

    assert [r.project.name for r in PF.portfolio_rows(session, TODAY, 14, status="Paused")] == ["b"]
    assert [r.project.name for r in PF.portfolio_rows(session, TODAY, 14, category="ai")] == ["a"]
    assert [r.project.name for r in PF.portfolio_rows(session, TODAY, 14, tool="Gemini")] == [
        "a", "b"]
    assert PF.portfolio_rows(session, TODAY, 14, data_classification="Public") == []


def test_rows_show_completion_and_milestones(session):
    from datetime import date

    from app.services import milestones as M
    from app.services import portfolio as PF
    from app.services import projects as P
    from app.services import registers as R
    p = P.create_project(session, name="A")
    R.create_action(session, p.id, "done", board_status="Done")
    R.create_action(session, p.id, "open")
    M.create_milestone(session, p.id, "shipped", status="Achieved", target_date=date(2026, 11, 1))
    M.create_milestone(session, p.id, "later", target_date=date(2027, 1, 1))
    M.create_milestone(session, p.id, "next", target_date=date(2026, 12, 20))
    M.create_milestone(session, p.id, "undated")
    empty = P.create_project(session, name="B")
    rows = {r.project.id: r for r in PF.portfolio_rows(session, date(2026, 12, 11), 14)}
    a, b = rows[p.id], rows[empty.id]
    assert (a.actions_done_pct, a.milestones_achieved, a.milestones_total) == (50.0, 1, 4)
    assert (a.next_milestone, a.next_milestone_date) == ("next", date(2026, 12, 20))
    assert (b.actions_done_pct, b.milestones_total, b.next_milestone) == (None, 0, None)
