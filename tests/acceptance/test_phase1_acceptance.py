"""Phase 1 acceptance tests (SRS 13.1): AT-009, 011, 012, 014, 017-019, 021-025.

Each test is end-to-end through services and the inbox, using synthetic data only.
"""
import copy
import io
import json
import socket
import sqlite3
import zipfile
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pytest

from app.config import ensure_data_folders
from app.integrations import backup, inbox
from app.services import export as export_service
from app.services import health, projects, registers
from app.services import update_import as updates
from app.services.errors import ValidationError
from app.utils import runtime

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = json.loads(
    (ROOT / "sample_data" / "2026-12-09T1430_PER-001_claude-code.json").read_text("utf-8"))


@pytest.fixture
def settings(tmp_path):
    return ensure_data_folders(tmp_path / "data", repo_root=tmp_path)


@pytest.fixture
def project(session):
    return projects.create_project(session, name="Personal PM build", status="Planned")


def drop(settings, doc, name):
    (settings.inbox_dir / f"{name}.json").write_text(
        json.dumps(doc | {"update_id": name}), encoding="utf-8")


def test_at009_overdue_actions(session, project):
    registers.create_action(session, project.id, "late", due_date=date(2026, 1, 1))
    registers.create_action(session, project.id, "later", due_date=date(2999, 1, 1))
    registers.create_action(session, project.id, "done late", due_date=date(2026, 1, 1),
                            board_status="Done")
    h = health.project_health(session, project, date(2026, 12, 9), 14)
    assert h.overdue_actions == 1


def test_at011_export_filtered_registers_to_excel(session, project):
    other = projects.create_project(session, name="Other")
    registers.create_action(session, project.id, "mine")
    registers.create_action(session, other.id, "theirs")
    frames = export_service.export_all(session, project_ids=[project.id])
    book = pd.read_excel(io.BytesIO(export_service.to_xlsx_bytes(frames)), sheet_name=None)
    assert list(book["actions"]["Title"]) == ["mine"]


def test_at012_restore_backup(settings, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(settings.data_dir))
    runtime.reset_database_cache()
    try:
        with runtime.db_session() as s:
            projects.create_project(s, name="Kept")
        info = backup.create_backup(settings)
        with runtime.db_session() as s:
            projects.create_project(s, name="Lost")
        backup.restore_backup(settings, info.path, confirm=True,
                              before_replace=runtime.reset_database_cache)
        with runtime.db_session() as s:
            assert [p.name for p in projects.list_projects(s)] == ["Kept"]
    finally:
        runtime.reset_database_cache()


def test_at014_core_functions_work_without_network(session, project, settings, monkeypatch):
    def no_network(*_a, **_k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    tool = registers.create_tool(session, "Offline tool")
    registers.create_session(session, project.id, date(2026, 12, 9), tool.id, "offline work")
    drop(settings, SAMPLE, "upd-offline")
    assert inbox.scan_inbox(session, settings)[0].disposition == "applied"
    export_service.to_xlsx_bytes(export_service.export_all(session))


def test_at017_only_selected_modules(session):
    p = projects.create_project(session, name="Small", modules=["actions", "links"])
    assert projects.module_enabled(p, "actions") and projects.module_enabled(p, "links")
    for hidden in ("ai_sessions", "decisions", "lessons", "outputs"):
        assert not projects.module_enabled(p, hidden)


def test_at018_session_with_required_fields_only(session, project):
    tool = registers.create_tool(session, "Claude")
    s = registers.create_session(session, project.id, date(2026, 12, 9), tool.id, "did stuff")
    assert s.project_id == project.id and s.tool_id == tool.id
    assert s.duration_minutes is None


def test_at019_stale_flag(session):
    active = projects.create_project(session, name="a", status="Active")
    paused = projects.create_project(session, name="p", status="Paused")
    tool = registers.create_tool(session, "T")
    for p in (active, paused):
        p.created_at = datetime(2026, 1, 1)
        registers.create_session(session, p.id, date(2026, 11, 1), tool.id, "old")
    today = date(2026, 12, 9)
    assert health.project_health(session, active, today, 14).stale
    assert not health.project_health(session, paused, today, 14).stale


def test_at021_no_secret_fields_in_schema_exports_or_backups(session, project, settings):
    bad = ("key", "password", "token", "secret")
    from app.database.connection import Base
    assert not [c.name for t in Base.metadata.tables.values() for c in t.columns
                if any(w in c.name.lower() for w in bad)]
    for frame in export_service.export_all(session).values():
        assert not [c for c in frame.columns if any(w in c.lower() for w in bad)]
    session.commit()
    # the in-memory test database is a file under tmp_path; back up a fresh copy of it
    db = Path(session.get_bind().url.database)
    snap_settings = ensure_data_folders(settings.data_dir)
    snap_settings.database_path.write_bytes(db.read_bytes())
    info = backup.create_backup(snap_settings)
    with zipfile.ZipFile(info.path) as zf:
        assert all(not any(w in n.lower() for w in bad) for n in zf.namelist())
        zf.extract(backup.DB_ENTRY, settings.data_dir / "x")
    conn = sqlite3.connect(settings.data_dir / "x" / backup.DB_ENTRY)
    try:
        tables = [r[0] for r in conn.execute("select name from sqlite_master where type='table'")]
        cols = [c[1] for t in tables for c in conn.execute(f'pragma table_info("{t}")')]
    finally:
        conn.close()
    assert not [c for c in cols if any(w in c.lower() for w in bad)]


def test_at022_no_closure_without_definition_of_done(session):
    p = projects.create_project(session, name="x", status="Active")
    with pytest.raises(ValidationError):
        projects.update_project(session, p.id, status="Completed")
    projects.update_project(session, p.id, status="Completed", definition_of_done="Shipped")
    assert p.status == "Completed"


def test_at023_valid_update_applied_status_waits(session, project, settings):
    drop(settings, SAMPLE, "upd-ok")
    (out,) = inbox.scan_inbox(session, settings)
    assert out.disposition == "applied"
    assert registers.list_sessions(session, project.id)
    assert registers.list_links(session, project.id)
    assert registers.list_lessons(session, project.id)
    assert len(registers.list_actions(session, project.id)) == 1
    assert project.status == "Planned"  # proposed Active is waiting
    assert any(i.kind == "status_change" for i in updates.list_review_items(session))


def test_at024_reimport_creates_no_duplicates(session, project, settings):
    drop(settings, SAMPLE, "upd-dup")
    inbox.scan_inbox(session, settings)
    before = (len(registers.list_sessions(session, project.id)),
              len(registers.list_actions(session, project.id)),
              len(registers.list_lessons(session, project.id)))
    drop(settings, SAMPLE, "upd-dup")
    assert inbox.scan_inbox(session, settings)[0].disposition == "duplicate"
    after = (len(registers.list_sessions(session, project.id)),
             len(registers.list_actions(session, project.id)),
             len(registers.list_lessons(session, project.id)))
    assert before == after


def test_at025_hold_unknown_project_and_secret_reject_malformed(session, project, settings):
    unknown = copy.deepcopy(SAMPLE)
    unknown["project"]["project_id"] = "PER-999"
    drop(settings, unknown, "upd-unknown")
    secret = copy.deepcopy(SAMPLE)
    secret["lessons"][0]["lesson"] = "key sk-ant-" + "z" * 30
    drop(settings, secret, "upd-secret")
    (settings.inbox_dir / "upd-broken.json").write_text("{oops", encoding="utf-8")
    outcomes = {o.file_name: o.disposition for o in inbox.scan_inbox(session, settings)}
    assert outcomes == {"upd-broken.json": "rejected", "upd-secret.json": "held",
                        "upd-unknown.json": "held"}
    assert (settings.rejected_dir / "upd-broken.json").exists()
    assert (settings.rejected_dir / "upd-broken.json.error.txt").exists()
    assert registers.list_sessions(session, project.id) == []
    assert len(projects.list_projects(session)) == 1
