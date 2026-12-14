from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import projects as P
from app.services import registers as R
from app.utils.runtime import db_session

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "app" / "pages"


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


def test_home_flags_stale_active_project():
    from datetime import datetime
    with db_session() as s:
        p = P.create_project(s, name="Old", status="Active")
        p.created_at = datetime(2026, 1, 1)
    at = AppTest.from_file(str(PAGES / "home.py"), default_timeout=30).run()
    html = " ".join(h.value for h in at.get("html"))
    assert "Stale" in html and "pm-chip" in html


def test_home_lists_overdue_actions_with_project_name():
    from datetime import date, timedelta
    with db_session() as s:
        p = P.create_project(s, name="Hobby", status="Active")
        R.create_action(s, p.id, "Late task", due_date=date.today() - timedelta(days=3))
    at = AppTest.from_file(str(PAGES / "home.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    html = " ".join(h.value for h in at.get("html"))
    assert "Late task" in html and "Hobby" in html and "Overdue" in html


def test_home_shows_progress_activity_milestones_and_notes():
    from datetime import date, timedelta

    from app.services import milestones as M
    with db_session() as s:
        p = P.create_project(s, name="Hobby", status="Active")
        R.create_action(s, p.id, "a", board_status="Done")
        M.create_milestone(s, p.id, "Beta", target_date=date.today() + timedelta(days=3))
        R.create_lesson(s, p.id, "Measure twice")
    at = AppTest.from_file(str(PAGES / "home.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    text = " ".join(h.value for h in at.get("html"))
    for expected in ("Project progress", "Projects by status", "Action flow", "Done per day",
                     "Upcoming milestones", "Beta", "Overdue and due soon", "Recent notes",
                     "Measure twice"):
        assert expected in text, expected
    for gone in ("AI spend", "Sessions per week", "Outputs to review", ">Tools<"):
        assert gone not in text, gone
    assert not [e for e in at.expander if "AI session" in e.label]
    assert "AI tool" not in [s.label for s in at.selectbox]


def test_weekly_review_has_no_session_or_tool_sections():
    with db_session() as s:
        P.create_project(s, name="Hobby", status="Active")
    at = AppTest.from_file(str(PAGES / "weekly.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    seen = " ".join([h.value for h in at.get("html")] + [h.value for h in at.subheader])
    assert "Stale projects" in seen and "Decisions recorded" in seen
    for gone in ("Session", "session", "Time spent", "Time logged", "tool"):
        assert gone not in seen, gone
