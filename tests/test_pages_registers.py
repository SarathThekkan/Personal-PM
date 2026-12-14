from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import projects as P
from app.services import registers as R
from app.utils.runtime import db_session
from app.utils.ui import PROJECT_KEY

PAGES = Path(__file__).resolve().parents[1] / "app" / "pages"


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


@pytest.fixture
def project():
    with db_session() as s:
        return P.create_project(s, name="p").id


def run(page: str, pid: int | None) -> AppTest:
    at = AppTest.from_file(str(PAGES / page), default_timeout=30)
    if pid is not None:
        at.session_state[PROJECT_KEY] = pid
    return at.run()












def test_action_board_add_move_and_overdue(project):  # AT-009 (UI)
    at = run("actions.py", project)
    next(t for t in at.text_input if t.label == "Title").set_value("Late task")
    next(d for d in at.date_input if d.label == "Due date").set_value(date(2020, 1, 1))
    next(b for b in at.button if b.label == "Add action").click().run()
    assert not at.exception, at.exception
    page = " ".join(h.value for h in at.get("html"))
    assert ">Overdue</span>" in page  # KPI chip
    with db_session() as s:
        action = R.list_actions(s, project)[0]
        action_id = action.id
        assert action.board_status == "Backlog"
    next(sb for sb in at.selectbox if sb.key == f"move_{action_id}").set_value("Done").run()
    with db_session() as s:
        assert R.list_actions(s, project)[0].board_status == "Done"
    assert ">Overdue</span>" not in " ".join(h.value for h in at.get("html"))  # done is not overdue










def test_milestones_page_add_and_update():
    from app.services import milestones as M
    with db_session() as s:
        pid = P.create_project(s, name="m", modules=["milestones"]).id
    at = run("milestones.py", pid)
    next(t for t in at.text_input if t.label == "Milestone").set_value("Beta")
    next(b for b in at.button if b.label == "Add milestone").click().run()
    assert not at.exception, at.exception
    next(sb for sb in at.selectbox if sb.label == "New status").set_value("Achieved")
    next(b for b in at.button if b.label == "Update status").click().run()
    with db_session() as s:
        assert M.list_milestones(s, pid)[0].status == "Achieved"


def test_weekly_review_page(project):
    with db_session() as s:
        t = R.create_tool(s, "Claude")
        R.create_session(s, project, date.today(), t.id, "worked today")
    at = run("weekly.py", project)
    assert not at.exception, at.exception
    assert any("AI sessions" in sh.value for sh in at.subheader)
    next(d for d in at.date_input if d.label == "From").set_value(date(2030, 1, 1)).run()
    assert at.error and "start date" in at.error[0].value


def test_alerts_page_lists_overdue_action(project):
    with db_session() as s:
        R.create_action(s, project, "late one", due_date=date(2020, 1, 1))
    at = run("alerts.py", project)
    assert not at.exception, at.exception
    assert any("Breaches" in sh.value for sh in at.subheader)
    assert at.dataframe




















def test_action_board_shows_more_button_for_long_columns(project):
    with db_session() as s:
        for i in range(8):
            R.create_action(s, project, f"task {i}")
    at = run("actions.py", project)
    assert not at.exception, at.exception
    more = next(b for b in at.button if b.label == "Show 2 more")
    more.click().run()
    assert not at.exception and not [b for b in at.button if b.label.startswith("Show ")]


def test_milestones_page_edits_the_target_date():
    from app.services import milestones as M
    with db_session() as s:
        pid = P.create_project(s, name="m", modules=["milestones"]).id
        M.create_milestone(s, pid, "Alpha")
    at = run("milestones.py", pid)
    next(d for d in at.date_input if d.label == "New target date").set_value(date(2027, 3, 1)).run()
    next(b for b in at.button if b.label == "Update target date").click().run()
    assert not at.exception, at.exception
    with db_session() as s:
        assert M.list_milestones(s, pid)[0].target_date == date(2027, 3, 1)


def test_milestones_page_edits_the_start_date():
    from app.services import milestones as M
    with db_session() as s:
        pid = P.create_project(s, name="m", modules=["milestones"]).id
        M.create_milestone(s, pid, "Alpha", target_date=date(2027, 3, 1))
    at = run("milestones.py", pid)
    next(d for d in at.date_input if d.label == "New start date").set_value(date(2027, 2, 1)).run()
    next(b for b in at.button if b.label == "Update start date").click().run()
    assert not at.exception, at.exception
    with db_session() as s:
        assert M.list_milestones(s, pid)[0].start_date == date(2027, 2, 1)
