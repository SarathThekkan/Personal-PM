"""/pm-update: a session file dropped in the inbox updates one project."""
import json
from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import milestones as M
from app.services import projects as P
from app.services import registers as R
from app.services import updates as U
from app.utils import runtime
from app.utils.runtime import db_session, get_settings

MAIN = str(Path(__file__).resolve().parents[1] / "app" / "main.py")
SETTINGS_PAGE = str(Path(__file__).resolve().parents[1] / "app" / "views" / "settings.py")


@pytest.fixture(autouse=True)
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))
    runtime.reset_database_cache()
    with db_session() as s:
        pid = P.create_project(s, name="Garden", status="Active").id
    yield pid
    runtime.reset_database_cache()


def payload(**changes) -> dict:
    data = {
        "schema": "pm-update/1",
        "project_id": "PER-001",
        "date": "2026-12-14",
        "next_action": "Wire the valve",
        "actions": [{"title": "Buy hoses", "status": "Done"},
                    {"title": "Wire the valve", "status": "Next", "due_date": "2026-12-20"}],
        "decisions": ["Use drip hoses"],
        "lessons": ["Test the valve first"],
        "milestones": [{"name": "First watering", "status": "Planned",
                        "target_date": "2027-03-01"}],
    }
    data.update(changes)
    return data


def drop(data, name="u1.json") -> Path:
    path = get_settings().inbox_dir / name
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def scan():
    return U.import_inbox(get_settings(), db_session)


def test_a_file_updates_the_project_and_moves_to_processed(project):
    path = drop(payload())
    (result,) = scan()
    assert result.ok, result.message
    assert not path.exists() and (path.parent / "processed" / "u1.json").exists()
    with db_session() as s:
        assert P.get_project(s, project).next_action == "Wire the valve"
        actions = {a.title: a for a in R.list_actions(s, project)}
        assert actions["Buy hoses"].completed_at is not None
        assert actions["Wire the valve"].due_date == date(2026, 12, 20)
        assert [d.decision for d in R.list_decisions(s, project)] == ["Use drip hoses"]
        assert [x.lesson for x in R.list_lessons(s, project)] == ["Test the valve first"]
        assert M.list_milestones(s, project)[0].target_date == date(2027, 3, 1)


def test_importing_again_updates_instead_of_duplicating(project):
    drop(payload())
    scan()
    drop(payload(actions=[{"title": "wire the valve", "status": "Done"}],
                 milestones=[{"name": "First watering", "status": "Achieved"}]), "u2.json")
    assert scan()[0].ok
    with db_session() as s:
        actions = {a.title: a.board_status for a in R.list_actions(s, project)}
        assert actions == {"Buy hoses": "Done", "Wire the valve": "Done"}
        assert len(R.list_decisions(s, project)) == len(R.list_lessons(s, project)) == 1
        (m,) = M.list_milestones(s, project)
        assert m.status == "Achieved" and m.target_date == date(2027, 3, 1)


@pytest.mark.parametrize(("data", "reason"), [
    ("{not json", "not valid JSON"),
    (payload(schema="other/1"), "schema"),
    (payload(project_id="PER-999"), "PER-999"),
    (payload(spend=1), "unknown"),
    (payload(actions=[{"title": "ok"}, {"title": "x", "status": "Someday"}]), "status"),
    (payload(lessons=["token = abcdefgh12345678"]), "secret"),
    (payload(decisions="one"), "decisions"),
])
def test_a_bad_file_is_rejected_and_changes_nothing(project, data, reason):
    path = drop(data)
    (result,) = scan()
    assert not result.ok and reason.lower() in result.message.lower()
    assert "abcdefgh12345678" not in result.message
    rejected = path.parent / "rejected"
    assert (rejected / "u1.json").exists() and (rejected / "u1.json.error.txt").exists()
    with db_session() as s:
        assert R.list_actions(s, project) == [] and R.list_decisions(s, project) == []
        assert P.get_project(s, project).next_action is None


def test_the_app_imports_waiting_files_when_it_starts(project):
    drop(payload())
    at = AppTest.from_file(MAIN, default_timeout=60).run()
    assert not at.exception, at.exception
    with db_session() as s:
        assert len(R.list_actions(s, project)) == 2


def test_settings_page_checks_the_inbox_on_request(project):
    at = AppTest.from_file(SETTINGS_PAGE, default_timeout=30).run()
    drop(payload())
    next(b for b in at.button if b.label == "Check inbox now").click().run()
    assert not at.exception, at.exception
    assert any("PER-001" in m.value for m in at.success)


def test_done_actions_get_the_date_of_the_file_not_of_the_import(project):
    drop(payload())
    drop(payload(date="2026-12-16", actions=[{"title": "Wire the valve", "status": "Done"},
                                             {"title": "Buy hoses", "status": "Done"}]), "u2.json")
    assert all(r.ok for r in scan())
    with db_session() as s:
        done = {a.title: a.completed_at.date() for a in R.list_actions(s, project)}
    assert done == {"Buy hoses": date(2026, 12, 14), "Wire the valve": date(2026, 12, 16)}


def test_a_file_dated_in_the_future_does_not_finish_actions_in_the_future(project):
    drop(payload(date="2999-01-01"))
    assert scan()[0].ok
    with db_session() as s:
        done = next(a for a in R.list_actions(s, project) if a.title == "Buy hoses")
        assert done.completed_at.year < 2999
