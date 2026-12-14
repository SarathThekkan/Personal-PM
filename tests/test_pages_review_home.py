from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.config import ensure_data_folders, resolve_data_dir
from app.services import projects as P
from app.services import registers as R
from app.utils.runtime import db_session

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "app" / "pages"
SAMPLE = (ROOT / "sample_data" / "2026-12-09T1430_PER-001_claude-code.json").read_text("utf-8")


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


def inbox_dir() -> Path:
    return ensure_data_folders(resolve_data_dir()).inbox_dir






def test_home_board_and_quick_capture():
    with db_session() as s:
        P.create_project(s, name="Hobby", status="Active")
    at = AppTest.from_file(str(PAGES / "home.py"), default_timeout=30).run()
    assert not at.exception
    assert any("Hobby" in h.value for h in at.get("html"))
    next(t for t in at.text_input if t.label == "…or a new tool name").set_value("Claude")
    next(t for t in at.text_area if t.label == "Summary").set_value("Planned the app")
    next(b for b in at.button if b.label == "Log session").click().run()
    assert not at.exception, at.exception
    with db_session() as s:
        assert len(R.list_sessions(s, 1)) == 1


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
