"""The sidebar project picker keeps every choice, however many are made in a row."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import projects as P
from app.utils.runtime import db_session
from app.utils.ui import ALL_PROJECTS, PROJECT_KEY

SCRIPT = """
import streamlit as st
from app.utils.ui import PROJECT_KEY, project_selector
project_selector()
if st.button("Pick the second"):
    st.session_state[PROJECT_KEY] = 2
    st.rerun()
"""


@pytest.fixture(autouse=True)
def ids(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))
    with db_session() as s:
        return [P.create_project(s, name=n, status="Active").id for n in ("Alpha", "Beta", "Gamma")]


def start():
    return AppTest.from_string(SCRIPT, default_timeout=30).run()


def shown(at):
    box = at.sidebar.selectbox[0]
    return box.options[box.index]


def choose(at, pid):
    at.sidebar.selectbox[0].set_value(pid or ALL_PROJECTS).run()
    assert not at.exception, at.exception


def test_every_choice_in_a_row_sticks(ids):
    at = start()
    assert at.session_state[PROJECT_KEY] is None and shown(at) == "All projects"
    for pid in (*ids, ids[0], None, ids[1]):
        choose(at, pid)
        assert at.session_state[PROJECT_KEY] == pid
        assert at.sidebar.selectbox[0].value == (pid or ALL_PROJECTS)


def test_picker_follows_a_project_set_by_a_page(ids):
    at = start()
    choose(at, ids[0])
    at.button[0].click().run()
    assert not at.exception, at.exception
    assert "Beta" in shown(at) and at.session_state[PROJECT_KEY] == ids[1]
    choose(at, ids[2])
    assert at.session_state[PROJECT_KEY] == ids[2]


def test_rename_keeps_the_choice_and_archive_clears_it(ids):
    at = start()
    choose(at, ids[1])
    with db_session() as s:
        P.update_project(s, ids[1], name="Renamed")
    at.run()
    assert "Renamed" in shown(at) and at.session_state[PROJECT_KEY] == ids[1]
    with db_session() as s:
        P.archive_project(s, ids[1])
    at.run()
    assert not at.exception, at.exception
    assert shown(at) == "All projects" and at.session_state[PROJECT_KEY] is None


def test_picker_and_menu_survive_in_the_whole_app(ids):
    """Streamlit runs files in a folder called `pages` on their own, without the menu or picker."""
    main = Path(__file__).resolve().parents[1] / "app" / "main.py"
    assert not (main.parent / "pages").exists()
    at = AppTest.from_file(str(main), default_timeout=60).run()
    at.switch_page("views/cockpit.py").run()
    for pid in (ids[0], ids[1], ids[2]):
        choose(at, pid)
        assert at.session_state[PROJECT_KEY] == pid
