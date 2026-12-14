from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.main import PAGES

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))


def test_main_shell_runs():
    at = AppTest.from_file(str(ROOT / "app" / "main.py"), default_timeout=30).run()
    assert not at.exception
    assert at.sidebar.selectbox[0].label == "Project"


@pytest.mark.parametrize("path", [p[0] for p in PAGES])
def test_each_page_runs(path):
    at = AppTest.from_file(str(ROOT / "app" / path), default_timeout=30).run()
    assert not at.exception, at.exception


def test_migration_failure_shows_clear_error(monkeypatch):
    from app.database.migrate import MigrationError
    from app.utils import runtime

    def boom(_settings):
        raise MigrationError("Database upgrade failed: test. Your data was backed up first.")
    runtime.reset_database_cache()
    monkeypatch.setattr(runtime, "upgrade_database", boom)
    at = AppTest.from_file(str(ROOT / "app" / "main.py"), default_timeout=30).run()
    assert not at.exception
    assert at.error and "backed up" in at.error[0].value
