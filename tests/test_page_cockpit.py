from datetime import date, timedelta
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import dashboard as D
from app.services import milestones as M
from app.services import projects as P
from app.services import registers as R
from app.utils.runtime import db_session
from app.utils.ui import PROJECT_KEY

PAGE = str(Path(__file__).resolve().parents[1] / "app" / "pages" / "cockpit.py")


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


def run(pid=None):
    at = AppTest.from_file(PAGE, default_timeout=30)
    if pid is not None:
        at.session_state[PROJECT_KEY] = pid
    return at.run()


def html(at):
    return " ".join(h.value for h in at.get("html"))


def test_no_project_selected():
    at = run()
    assert not at.exception and "Select a project" in html(at)




def test_empty_personal_project_shows_unknowns_not_zeros():
    with db_session() as s:
        pid = P.create_project(s, name="Fresh", status="Active").id
    at = run(pid)
    assert not at.exception, at.exception
    text = html(at)
    assert "Fresh" in text and "No outputs yet." in text and "No AI sessions logged for this project." in text
    assert "no budget set" in text


def test_populated_cockpit_renders():
    with db_session() as s:
        p = P.create_project(s, name="Garden", status="Active", goal="Water plants",
                             next_action="Buy sensor")
        t = R.create_tool(s, "Claude")
        R.create_session(s, p.id, date.today(), t.id, "Did stuff", duration_minutes=90)
        R.create_action(s, p.id, "a", board_status="Done")
        R.create_output(s, p.id, "report")
        R.create_decision(s, p.id, "Use sqlite")
        M.create_milestone(s, p.id, "Alpha", target_date=date.today() + timedelta(days=5))
        M.create_milestone(s, p.id, "No date")
        pid = p.id
    at = run(pid)
    assert not at.exception, at.exception
    text = html(at)
    assert "1 h 30 min" in text and "Did stuff" in text and "Use sqlite" in text
    assert any("Buy sensor" in i.value for i in at.info)
    assert "No date" in text and "0 of 2 achieved (0%)" in text


def test_undated_milestones_are_listed_with_completion():
    with db_session() as s:
        pid = P.create_project(s, name="No dates", status="Active").id
        M.create_milestone(s, pid, "Design done", status="Achieved")
        M.create_milestone(s, pid, "Build done")
    at = run(pid)
    text = html(at)
    assert not at.exception, at.exception
    assert "1 of 2 achieved (50%)" in text and "Design done" in text and "Build done" in text
    assert "No milestones with a target date." not in text


def test_milestone_timeline_service(session):
    p = P.create_project(session, name="p")
    M.create_milestone(session, p.id, "late", target_date=date(2026, 12, 20), status="Missed")
    M.create_milestone(session, p.id, "early", target_date=date(2026, 12, 1))
    M.create_milestone(session, p.id, "none")
    tl = D.milestone_timeline(session, p.id)
    assert [r["name"] for r in tl.rows] == ["early", "late"]
    assert tl.undated == [("none", "Planned")] and (tl.achieved, tl.total) == (0, 3)
    assert [r["critical"] for r in tl.rows] == [False, True]
    assert tl.rows[0]["end"] == date(2026, 12, 2)


def test_recent_lists_are_newest_first_and_limited(session):
    p = P.create_project(session, name="p")
    t = R.create_tool(session, "T")
    for i in range(7):
        R.create_session(session, p.id, date(2026, 12, 1 + i), t.id, f"s{i}")
        R.create_decision(session, p.id, f"d{i}")
    assert [s.outcome_summary for s in D.recent_sessions(session, p.id)] == [f"s{i}" for i in (6, 5, 4, 3, 2)]
    assert [d.decision for d in D.recent_decisions(session, p.id, limit=2)] == ["d6", "d5"]


def test_milestone_with_a_start_date_is_a_bar(session):
    p = P.create_project(session, name="p")
    M.create_milestone(session, p.id, "bar", start_date=date(2026, 12, 1),
                       target_date=date(2026, 12, 20))
    (row,) = D.milestone_timeline(session, p.id).rows
    assert (row["start"], row["end"]) == (date(2026, 12, 1), date(2026, 12, 21))
    assert row["milestone"] is False
