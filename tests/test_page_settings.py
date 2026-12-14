"""P06: the Settings page (Export and backup)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.services import export as E
from app.services import notes as N
from app.services import projects as P
from app.services import registers as R
from app.ui import shell
from app.utils import runtime
from app.utils.runtime import db_session, get_settings

PAGE = str(Path(__file__).resolve().parents[1] / "app" / "pages" / "settings.py")


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))
    runtime.reset_database_cache()
    yield
    runtime.reset_database_cache()


def run():
    return AppTest.from_file(PAGE, default_timeout=30).run()


def button(at, label):
    return next(b for b in at.button if b.label == label)


def project_names():
    with db_session() as s:
        return [p.name for p in P.list_projects(s)]


def test_settings_section_is_last_and_holds_the_page():
    section, items = shell.SECTIONS[-1]
    assert section == "Settings" and [i.path for i in items] == ["pages/settings.py"]


def test_create_backup_now():
    with db_session() as s:
        P.create_project(s, name="Kept")
    at = run()
    assert not at.exception, at.exception
    button(at, "Create backup now").click().run()  # an older one, so there is a choice
    before = len(list(get_settings().backups_dir.glob("pm_backup_*.zip")))
    button(at, "Create backup now").click().run()
    assert not at.exception, at.exception
    assert len(list(get_settings().backups_dir.glob("pm_backup_*.zip"))) == before + 1
    assert any("Backup created" in m.value for m in at.success)
    newest = max(p.name for p in get_settings().backups_dir.glob("pm_backup_*.zip"))
    assert at.selectbox[0].value == newest


def test_restore_needs_confirmation_then_replaces_data():
    with db_session() as s:
        P.create_project(s, name="Kept")
    at = run()
    button(at, "Create backup now").click().run()
    with db_session() as s:
        P.create_project(s, name="Lost")
    assert button(at, "Restore").disabled
    next(c for c in at.checkbox if c.label.startswith("Replace the current data")).check().run()
    assert not button(at, "Restore").disabled
    button(at, "Restore").click().run()
    assert not at.exception, at.exception
    assert project_names() == ["Kept"]
    assert any("Restored" in m.value for m in at.success)
    assert not next(c for c in at.checkbox if c.label.startswith("Replace")).value


def test_export_offers_excel_and_notes_are_opt_in():
    with db_session() as s:
        P.create_project(s, name="p")
    at = run()
    assert not at.exception, at.exception
    assert at.get("download_button")
    assert not next(c for c in at.checkbox if c.label == "Include sticky notes").value


def test_export_selection_leaves_out_notes_and_ai_registers(session):
    p = P.create_project(session, name="Alpha")
    R.create_action(session, p.id, "A1")
    N.save_note(session, p.id, "=private")
    assert not {"ai_tools", "ai_sessions", "links", "outputs", "notes"} & set(E.EXPORT_CHOICES)
    plain = E.export_selected(session, ["projects", "actions"])
    assert list(plain) == ["projects", "actions"]
    with_notes = E.export_selected(session, ["actions"], include_notes=True)
    assert list(with_notes) == ["actions", "sticky_notes"]
    assert list(with_notes["sticky_notes"]["Note"]) == ["=private"]
    assert "'=private" in E.to_csv_bytes(with_notes["sticky_notes"]).decode("utf-8-sig")
    assert E.export_selected(session, [], project_ids=[p.id + 1], include_notes=True)["sticky_notes"].empty


def test_backups_are_listed_newest_first_whatever_their_label(tmp_path):
    from app.config import ensure_data_folders
    from app.integrations import backup
    settings = ensure_data_folders(tmp_path / "d", repo_root=tmp_path)
    names = ["pm_pre_migration_20261201T000000000000.zip", "pm_auto_20261203T000000000000.zip",
             "pm_backup_20261202T000000000000.zip"]
    for name in names:
        (settings.backups_dir / name).write_bytes(b"")
    assert [p.name for p in backup.list_backups(settings)] == [names[1], names[2], names[0]]
