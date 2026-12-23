from datetime import date, timedelta
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import dashboard as D
from app.services import milestones as M
from app.services import notes as N
from app.services import projects as P
from app.services import registers as R
from app.utils.runtime import db_session
from app.utils.ui import PROJECT_KEY

PAGE = str(Path(__file__).resolve().parents[1] / "app" / "views" / "cockpit.py")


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




def test_undated_milestones_are_listed_with_completion():
    with db_session() as s:
        pid = P.create_project(s, name="No dates", status="Active").id
        M.create_milestone(s, pid, "Design done", status="Achieved")
        M.create_milestone(s, pid, "Build done")
    at = run(pid)
    at.toggle[0].set_value(True).run()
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


def test_milestone_with_a_start_date_is_a_bar(session):
    p = P.create_project(session, name="p")
    M.create_milestone(session, p.id, "bar", start_date=date(2026, 12, 1),
                       target_date=date(2026, 12, 20))
    (row,) = D.milestone_timeline(session, p.id).rows
    assert (row["start"], row["end"]) == (date(2026, 12, 1), date(2026, 12, 21))
    assert row["milestone"] is False


def test_empty_personal_project_shows_empty_states():
    with db_session() as s:
        pid = P.create_project(s, name="Fresh", status="Active").id
    at = run(pid)
    assert not at.exception, at.exception
    text = html(at)
    for expected in ("Fresh", "No milestones yet.", "No actions yet.",
                     "Nothing overdue or due in the next 7 days.", "No decisions or lessons yet."):
        assert expected in text, expected
    for gone in ("AI spend", "Sessions per week", "Recent sessions", "Outputs by verification"):
        assert gone not in text, gone


def test_populated_cockpit_renders():
    with db_session() as s:
        p = P.create_project(s, name="Garden", status="Active", goal="Water plants",
                             next_action="Buy sensor")
        R.create_action(s, p.id, "a", board_status="Done")
        R.create_action(s, p.id, "Fix pump", due_date=date.today() - timedelta(days=2))
        R.create_decision(s, p.id, "Use sqlite")
        R.create_lesson(s, p.id, "Label the hoses")
        M.create_milestone(s, p.id, "Alpha", target_date=date.today() + timedelta(days=5))
        M.create_milestone(s, p.id, "No date")
        pid = p.id
    at = run(pid)
    assert not at.exception, at.exception
    text = html(at)
    for expected in ("Fix pump", "Use sqlite", "Label the hoses", "No date",
                     "0 of 2 achieved (0%)", "Actions by status",
                     "1 of 2 done, 1 left", "Overdue / due in 7 days"):
        assert expected in text, expected
    assert any("Buy sensor" in i.value for i in at.info)


def note_box(at):
    return next(t for t in at.text_area if t.label == "Sticky note")


def test_sticky_note_autosaves_and_reloads_per_project():
    with db_session() as s:
        a = P.create_project(s, name="A", status="Active").id
        b = P.create_project(s, name="B", status="Active").id
        N.save_note(s, b, "note for B")
    at = run(a)
    assert note_box(at).value == "" and not [c for c in at.caption if c.value == "Saved"]
    note_box(at).set_value("note for A").run()
    assert not at.exception, at.exception
    assert [c.value for c in at.caption if c.value == "Saved"]
    with db_session() as s:
        assert N.get_note(s, a) == "note for A"
    at.session_state[PROJECT_KEY] = b
    at.run()
    assert note_box(at).value == "note for B"
    assert not [c for c in at.caption if c.value == "Saved"]
    at.session_state[PROJECT_KEY] = a
    at.run()
    assert note_box(at).value == "note for A"


def test_no_sticky_note_without_a_project():
    assert not run().text_area


def add_note(at, kind, text):
    next(r for r in at.radio if r.label == "Type").set_value(kind)
    next(t for t in at.text_input if t.label == "New decision or lesson").set_value(text)
    next(b for b in at.button if b.label == "Add").click()
    return at.run()


def test_add_a_decision_and_a_lesson_from_the_cockpit():
    with db_session() as s:
        pid = P.create_project(s, name="Garden", status="Active").id
    at = add_note(run(pid), "Decision", "Use drip hoses")
    assert not at.exception, at.exception
    at = add_note(at, "Lesson", "Test the valve first")
    assert not at.exception, at.exception
    with db_session() as s:
        (decision,), (lesson,) = R.list_decisions(s, pid), R.list_lessons(s, pid)
        assert (decision.decision, decision.decided_on) == ("Use drip hoses", date.today())
        assert (lesson.lesson, lesson.recorded_on) == ("Test the valve first", date.today())
    text = html(at)
    assert "Use drip hoses" in text and "Test the valve first" in text
    assert next(t for t in at.text_input if t.label == "New decision or lesson").value == ""


def test_an_empty_note_is_refused():
    with db_session() as s:
        pid = P.create_project(s, name="Garden", status="Active").id
    at = add_note(run(pid), "Lesson", "   ")
    assert not at.exception, at.exception
    assert at.error
    with db_session() as s:
        assert R.list_lessons(s, pid) == []


def test_cockpit_dropped_the_daily_chart():
    with db_session() as s:
        pid = P.create_project(s, name="p", status="Active").id
        R.create_action(s, pid, "a", board_status="Done")
    assert "Done per day" not in html(run(pid))


def test_next_milestones_are_open_ones_with_dates_first(session):
    p = P.create_project(session, name="p")
    M.create_milestone(session, p.id, "done", target_date=date(2026, 1, 1), status="Achieved")
    for month in range(1, 5):
        M.create_milestone(session, p.id, f"m{month}", target_date=date(2027, month, 1))
    M.create_milestone(session, p.id, "loose 1")
    M.create_milestone(session, p.id, "loose 2")
    tl = D.milestone_timeline(session, p.id)
    short = tl.next_open(5)
    assert [r["name"] for r in short.rows] == ["m1", "m2", "m3", "m4"]
    assert short.undated == [("loose 1", "Planned")]
    assert (short.achieved, short.total) == (1, 7)  # the count still covers every milestone
    assert [r["achieved"] for r in tl.rows] == [True, False, False, False, False]


def test_all_milestones_are_shown_on_request():
    with db_session() as s:
        pid = P.create_project(s, name="p", status="Active").id
        M.create_milestone(s, pid, "Old one", status="Achieved")
        for i in range(6):
            M.create_milestone(s, pid, f"Step {i}")
    at = run(pid)
    assert "Step 4" in html(at) and "Step 5" not in html(at) and "Old one" not in html(at)
    toggle = next(t for t in at.toggle if t.label == "Show all 7 milestones")
    toggle.set_value(True).run()
    assert not at.exception, at.exception
    assert "Step 5" in html(at) and "Old one" in html(at)


def test_no_toggle_when_nothing_is_hidden():
    with db_session() as s:
        pid = P.create_project(s, name="p", status="Active").id
        M.create_milestone(s, pid, "Only")
    assert not run(pid).toggle


def test_long_attention_list_is_cut_with_a_pointer_to_the_board():
    with db_session() as s:
        pid = P.create_project(s, name="p", status="Active").id
        for i in range(8):
            R.create_action(s, pid, f"late {i}", due_date=date.today() - timedelta(days=9 - i))
    at = run(pid)
    assert "late 5" in html(at) and "late 6" not in html(at)
    assert any("2 more" in c.value for c in at.caption)
