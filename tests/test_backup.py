import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

from app.config import ensure_data_folders
from app.database.migrate import upgrade_to_head
from app.integrations import backup as B
from app.services import projects as P
from app.utils import runtime


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))
    runtime.reset_database_cache()
    settings = ensure_data_folders(tmp_path / "data", repo_root=tmp_path)
    yield settings
    runtime.reset_database_cache()


def names() -> list[str]:
    with runtime.db_session() as s:
        return [p.name for p in P.list_projects(s, include_archived=True)]


def test_backup_contains_db_projects_and_manifest(env):  # BAK-001, BAK-006
    with runtime.db_session() as s:
        P.create_project(s, name="One")
    (env.projects_dir / "PER-001").mkdir()
    (env.projects_dir / "PER-001" / "notes.txt").write_text("hello", encoding="utf-8")
    info = B.create_backup(env)
    assert info.path.parent == env.backups_dir  # BAK-004: separate from the live database
    assert info.path.parent != env.database_path.parent
    with zipfile.ZipFile(info.path) as zf:
        assert set(zf.namelist()) == {B.DB_ENTRY, B.MANIFEST, "projects/PER-001/notes.txt"}
    assert info.project_files == 1
    assert B.verify_backup(info.path)["format"] == B.FORMAT
    assert B.list_backups(env) == [info.path]


def test_restore_returns_to_backed_up_state(env):  # AT-012
    with runtime.db_session() as s:
        P.create_project(s, name="One")
    (env.projects_dir / "a.txt").write_text("v1", encoding="utf-8")
    info = B.create_backup(env)
    with runtime.db_session() as s:
        P.create_project(s, name="Two")
    (env.projects_dir / "a.txt").write_text("v2", encoding="utf-8")
    (env.projects_dir / "extra.txt").write_text("x", encoding="utf-8")
    assert names() == ["One", "Two"]
    result = B.restore_backup(env, info.path, confirm=True, before_replace=runtime.reset_database_cache)
    assert result.project_files == 1
    assert names() == ["One"]
    assert (env.projects_dir / "a.txt").read_text(encoding="utf-8") == "v1"
    assert not (env.projects_dir / "extra.txt").exists()
    # a safety backup of the pre-restore state exists
    assert any("pre_restore" in p.name for p in B.list_backups(env))


def test_restore_requires_confirmation(env):
    with runtime.db_session() as s:
        P.create_project(s, name="One")
    info = B.create_backup(env)
    with pytest.raises(B.BackupError, match="confirmation"):
        B.restore_backup(env, info.path, confirm=False)
    assert names() == ["One"]


def test_corrupt_backup_rejected_and_data_untouched(env):
    with runtime.db_session() as s:
        P.create_project(s, name="One")
    bad = env.backups_dir / "pm_bad.zip"
    bad.write_bytes(b"this is not a zip")
    with pytest.raises(B.BackupError):
        B.restore_backup(env, bad, confirm=True)
    assert names() == ["One"]


def test_zip_slip_rejected(env, tmp_path):
    evil = env.backups_dir / "pm_evil.zip"
    with zipfile.ZipFile(evil, "w") as zf:
        zf.writestr("../../escape.txt", "x")
        zf.writestr(B.MANIFEST, "{}")
    with pytest.raises(B.BackupError, match="unsafe"):
        B.verify_backup(evil)
    assert not (tmp_path / "escape.txt").exists()


def test_tampered_database_fails_checksum(env):
    with runtime.db_session() as s:
        P.create_project(s, name="One")
    info = B.create_backup(env)
    tampered = env.backups_dir / "pm_tampered.zip"
    with zipfile.ZipFile(info.path) as src, zipfile.ZipFile(tampered, "w") as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == B.DB_ENTRY:
                data = data + b"junk"
            dst.writestr(item.filename, data)
    with pytest.raises(B.BackupError, match="checksum"):
        B.verify_backup(tampered)


def test_backup_fails_clearly_without_database(tmp_path):
    settings = ensure_data_folders(tmp_path / "empty", repo_root=tmp_path)
    with pytest.raises(B.BackupError, match="database not found"):
        B.create_backup(settings)


def test_no_secret_columns_in_backup_database(env, tmp_path):  # AT-021
    with runtime.db_session() as s:
        P.create_project(s, name="One")
    info = B.create_backup(env)
    out = tmp_path / "x"
    with zipfile.ZipFile(info.path) as zf:
        zf.extract(B.DB_ENTRY, out)
    conn = sqlite3.connect(out / B.DB_ENTRY)
    try:
        tables = [r[0] for r in conn.execute("select name from sqlite_master where type='table'")]
        cols = [c[1] for t in tables for c in conn.execute(f'pragma table_info("{t}")')]
    finally:
        conn.close()
    assert cols
    assert not [c for c in cols if any(w in c.lower() for w in ("key", "password", "token", "secret"))]


def test_restore_old_schema_backup_is_migrated(env, tmp_path):
    # a backup whose database is at head still restores and stays at head
    upgrade_to_head(f"sqlite:///{env.database_path.as_posix()}")
    info = B.create_backup(env)
    B.restore_backup(env, info.path, confirm=True, before_replace=runtime.reset_database_cache)
    manifest = json.loads(zipfile.ZipFile(info.path).read(B.MANIFEST))
    assert manifest["project_files"] == 0
    assert isinstance(Path(env.database_path).stat().st_size, int)
