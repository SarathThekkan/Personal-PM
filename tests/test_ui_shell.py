import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import projects as P
from app.ui import shell

ROOT = Path(__file__).resolve().parents[1]


def names(sections):
    return {s: [i.title for i in items] for s, items in sections}


def test_sections_are_in_spec_order():
    assert [s for s, _ in shell.SECTIONS] == [
        "Overview", "Work", "Settings"]


def test_every_item_uses_a_material_icon_and_no_emoji():
    for item in shell.all_items():
        assert re.fullmatch(r"[a-z_]+", item.icon), item
    main_src = (ROOT / "app" / "main.py").read_text("utf-8")
    assert not re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", main_src)


def test_every_page_file_is_listed_once():
    listed = [i.path for i in shell.all_items()]
    assert len(listed) == len(set(listed))
    on_disk = {f"views/{p.name}" for p in (ROOT / "app" / "views").glob("*.py")
               if p.name != "__init__.py"}
    assert on_disk == set(listed)
    assert sum(i.default for i in shell.all_items()) == 1


def test_sections_are_the_same_with_or_without_a_project(session):
    hobby = P.create_project(session, name="hobby")
    assert names(shell.visible_sections(None)) == names(shell.visible_sections(hobby))
    assert names(shell.visible_sections(None))["Overview"] == ["Portfolio", "Alerts", "Weekly review"]


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


def test_shell_runs_with_logo_and_sections():
    at = AppTest.from_file(str(ROOT / "app" / "main.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert (ROOT / "app" / "static" / "logo.svg").is_file()
