from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import projects as P
from app.utils.runtime import db_session
from app.utils.ui import PROJECT_KEY

PAGE = str(Path(__file__).resolve().parents[1] / "app" / "pages" / "projects.py")


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


def test_create_project_via_page_with_selected_modules_only():
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    at.text_input[0].set_value("Home lab")
    ms = next(m for m in at.multiselect if m.label == "Enabled modules")
    assert ms.options == ["Actions", "Milestones"]  # no modules for pages that are gone
    ms.set_value(["actions"])
    next(b for b in at.button if b.label == "Create project").click().run()
    assert not at.exception
    with db_session() as s:
        projects = P.list_projects(s)
        assert [p.name for p in projects] == ["Home lab"]
        p = projects[0]
        assert P.module_enabled(p, "actions") and not P.module_enabled(p, "milestones")
        assert not P.module_enabled(p, "ai_sessions")  # AT-017: only selected modules


def test_edit_form_has_no_ai_leftovers_and_keeps_older_modules():
    with db_session() as s:
        P.create_project(s, name="Old", modules=["actions", "links"])
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    assert not at.exception, at.exception
    assert not [m for m in at.metric if "Time spent" in m.label]
    next(b for b in at.button if b.label == "Save changes").click().run()
    assert not at.exception, at.exception
    with db_session() as s:
        p = P.get_project(s, 1)
        assert P.module_enabled(p, "actions") and P.module_enabled(p, "links")


def test_page_shows_validation_error_for_empty_name():
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    next(b for b in at.button if b.label == "Create project").click().run()
    assert at.error and "name is required" in at.error[0].value


def test_edit_archive_and_reopen_via_page():
    with db_session() as s:
        P.create_project(s, name="Old")
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    next(t for t in at.text_input if t.label == "Name" and t.value == "Old").set_value("New")
    next(b for b in at.button if b.label == "Save changes").click().run()
    with db_session() as s:
        assert P.get_project(s, 1).name == "New"
    next(b for b in at.button if b.label == "Archive project").click().run()
    with db_session() as s:
        assert P.get_project(s, 1).archived_at is not None
    next(c for c in at.checkbox if c.label == "Show archived").check().run()
    next(b for b in at.button if b.label == "Reopen project").click().run()
    with db_session() as s:
        assert P.get_project(s, 1).archived_at is None


def test_closing_without_definition_of_done_is_refused_on_page():  # AT-022 (UI)
    with db_session() as s:
        P.create_project(s, name="Open", status="Active")
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    next(sb for sb in at.selectbox if sb.label == "Status" and sb.value == "Active").set_value("Completed")
    next(b for b in at.button if b.label == "Save changes").click().run()
    assert at.error and "definition of done" in at.error[0].value
    with db_session() as s:
        assert P.get_project(s, 1).status == "Active"


def click_row(monkeypatch, row, *, archived=False):
    """Click a cell of the project table; returns the app and the pages it opened."""
    opened = []
    monkeypatch.setattr("streamlit.switch_page", opened.append)
    at = AppTest.from_file(PAGE, default_timeout=30).run()
    if archived:
        next(c for c in at.checkbox if c.label == "Show archived").check().run()
    key = next(d.key for d in at.dataframe)
    at.session_state[key] = {"selection": {"rows": [], "columns": [], "cells": [(row, "Name")]}}
    at.run()
    assert not at.exception, at.exception
    return at, opened


def test_clicking_a_listed_project_opens_its_cockpit(monkeypatch):
    with db_session() as s:
        P.create_project(s, name="First")
        second = P.create_project(s, name="Second").id
    at, opened = click_row(monkeypatch, 1)
    assert opened == ["pages/cockpit.py"]
    assert at.session_state[PROJECT_KEY] == second


def test_clicking_an_archived_project_explains_instead_of_opening(monkeypatch):
    with db_session() as s:
        P.archive_project(s, P.create_project(s, name="Old").id)
    at, opened = click_row(monkeypatch, 0, archived=True)
    assert opened == [] and any("Reopen" in i.value for i in at.info)
