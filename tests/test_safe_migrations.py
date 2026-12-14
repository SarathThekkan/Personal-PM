"""T20: automatic backup before any pending migration; clear failure; no data loss (SRS 14.3)."""
import shutil
import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory

from app.config import ensure_data_folders
from app.database import migrate as M
from app.database.connection import sqlite_url
from app.integrations import backup as B
from app.integrations.backup import upgrade_database

NL = chr(10)
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings(tmp_path):
    return ensure_data_folders(tmp_path / "data", repo_root=tmp_path)


def make_scripts(tmp_path: Path, body: str | None) -> Path:
    """Copy the real migrations and optionally add a fake 0003 on top."""
    dest = tmp_path / "scripts_dir"
    shutil.copytree(REPO / "app" / "database" / "migrations", dest,
                    ignore=shutil.ignore_patterns("__pycache__"))
    if body:
        header = [
            "import sqlalchemy as sa",
            "from alembic import op",
            'revision = "9001"',
            f'down_revision = "{ScriptDirectory(str(dest)).get_current_head()}"',
            "branch_labels = None",
            "depends_on = None",
            "",
            "",
            "def upgrade():",
        ]
        lines = header + ["    " + line for line in body.splitlines()]
        lines += ["", "", "def downgrade():", "    pass", ""]
        (dest / "versions" / "9001_next.py").write_text(NL.join(lines), encoding="utf-8")
    return dest


def v010_database(settings) -> str:
    """A database as released in v0.1.0 (at 0002) holding a project."""
    url = sqlite_url(settings.database_path)
    command.upgrade(M.alembic_config(url), "0002")
    con = sqlite3.connect(settings.database_path)
    con.execute("insert into projects (business_id, track, data_classification, name, priority,"
                " status, created_at, updated_at) values ('PER-001','Personal','Personal','Keep me',"
                "'Medium','Active','2026-12-01','2026-12-01')")
    con.commit()
    con.close()
    return url


def project_names(settings) -> list[str]:
    con = sqlite3.connect(settings.database_path)
    try:
        return [r[0] for r in con.execute("select name from projects")]
    finally:
        con.close()


def test_pending_detection(settings, tmp_path):
    url = sqlite_url(settings.database_path)
    scripts = make_scripts(tmp_path, 'op.create_table("later", sa.Column("id", sa.Integer, primary_key=True))')
    assert M.has_user_data(settings.database_path) is False
    M.upgrade_to_head(url)
    assert M.has_user_data(settings.database_path) is True
    assert M.pending_revisions(url) == []
    assert M.pending_revisions(url, scripts) == ["9001"]


def test_fresh_database_is_created_without_backup(settings):
    upgrade_database(settings)
    assert B.list_backups(settings) == []
    assert settings.database_path.exists()


def test_up_to_date_database_makes_no_backup(settings):
    v010_database(settings)
    upgrade_database(settings)  # 0002 -> head: one backup
    assert len(B.list_backups(settings)) == 1
    upgrade_database(settings)  # already at head: no further backup
    assert len(B.list_backups(settings)) == 1


def test_real_upgrade_from_v010_keeps_data_and_adds_spend_tables(settings):
    v010_database(settings)
    upgrade_database(settings)
    assert project_names(settings) == ["Keep me"]
    con = sqlite3.connect(settings.database_path)
    tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    con.close()
    assert {"ai_usage_costs", "subscription_allocations", "spend_budgets"} <= tables


def test_pending_migration_backs_up_first_and_keeps_data(settings, tmp_path):
    v010_database(settings)
    scripts = make_scripts(tmp_path, 'op.create_table("later", sa.Column("id", sa.Integer, primary_key=True))')
    upgrade_database(settings, script_location=scripts)
    (backup,) = B.list_backups(settings)
    assert "pre_migration" in backup.name
    assert project_names(settings) == ["Keep me"]  # AT: no data loss
    con = sqlite3.connect(settings.database_path)
    tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    con.close()
    assert "later" in tables
    B.verify_backup(backup)  # the safety backup itself is valid


def test_failed_migration_stops_with_clear_message_and_backup_exists(settings, tmp_path):
    v010_database(settings)
    scripts = make_scripts(tmp_path, 'op.create_table("half", sa.Column("id", sa.Integer))\nraise RuntimeError("boom")')
    with pytest.raises(M.MigrationError) as err:
        upgrade_database(settings, script_location=scripts)
    msg = str(err.value)
    assert "boom" in msg and "backup" in msg.lower() and "pre_migration" in msg
    assert project_names(settings) == ["Keep me"]
    assert len(B.list_backups(settings)) == 1


def test_failed_backup_blocks_migration(settings, tmp_path, monkeypatch):
    v010_database(settings)
    scripts = make_scripts(tmp_path, 'op.create_table("later", sa.Column("id", sa.Integer, primary_key=True))')

    def broken(*_a, **_k):
        raise B.BackupError("disk full")
    monkeypatch.setattr(B, "create_backup", broken)
    with pytest.raises(M.MigrationError, match="disk full"):
        upgrade_database(settings, script_location=scripts)
    con = sqlite3.connect(settings.database_path)
    tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    con.close()
    assert "later" not in tables  # migration was not attempted
