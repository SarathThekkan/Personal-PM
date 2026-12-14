import os
import sqlite3
from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from app.config import AutoBackup, ensure_data_folders
from app.database.connection import utcnow
from app.integrations import backup as B

NOW = datetime(2026, 12, 20, 9, 0, 0)


@pytest.fixture
def settings(tmp_path):
    s = ensure_data_folders(tmp_path / "data", repo_root=tmp_path)
    sqlite3.connect(s.database_path).close()
    return s


def make_old(settings, stamp: datetime, label="auto"):
    path = settings.backups_dir / f"pm_{label}_{stamp:%Y%m%dT%H%M%S%f}.zip"
    path.write_bytes(b"x")
    return path


def touch_db(settings, when: datetime):
    ts = when.replace(tzinfo=__import__("datetime").UTC).timestamp()
    os.utime(settings.database_path, (ts, ts))


def test_first_run_makes_automatic_backup(settings):
    info = B.run_auto_backup(settings, NOW)
    assert info is not None and "pm_auto_" in info.path.name
    assert B.last_status(settings)["ok"] is True


def test_only_once_per_day(settings):
    make_old(settings, NOW - timedelta(hours=2))
    assert B.run_auto_backup(settings, NOW) is None


def test_next_day_without_changes_does_nothing(settings):
    yesterday = NOW - timedelta(days=1)
    make_old(settings, yesterday)
    touch_db(settings, yesterday - timedelta(hours=1))  # unchanged since that backup
    assert B.run_auto_backup(settings, NOW) is None


def test_next_day_with_changes_backs_up(settings):
    yesterday = NOW - timedelta(days=1)
    make_old(settings, yesterday)
    touch_db(settings, NOW - timedelta(hours=1))
    assert B.run_auto_backup(settings, NOW) is not None


def test_disabled_and_missing_database(settings, tmp_path):
    off = replace(settings, backup=AutoBackup(enabled=False))
    assert B.run_auto_backup(off, NOW) is None
    settings.database_path.unlink()
    assert B.run_auto_backup(settings, NOW) is None


def test_retention_prunes_only_automatic_backups(settings):
    now = utcnow()  # the new file is stamped with the real clock
    keep2 = replace(settings, backup=AutoBackup(retention=2))
    manual = make_old(keep2, now - timedelta(days=30), "backup")
    pre = make_old(keep2, now - timedelta(days=31), "pre_migration")
    olds = [make_old(keep2, now - timedelta(days=d)) for d in (5, 4, 3)]
    touch_db(keep2, now - timedelta(hours=1))
    info = B.run_auto_backup(keep2, now)
    left = {p.name for p in keep2.backups_dir.glob("*.zip")}
    assert info.path.name in left and olds[2].name in left and len(left) == 4
    assert olds[0].name not in left and olds[1].name not in left
    assert manual.name in left and pre.name in left


def test_failure_is_recorded_not_raised(settings, monkeypatch):
    def boom(*a, **k):
        raise sqlite3.OperationalError("disk full")
    monkeypatch.setattr(B, "_snapshot_db", boom)
    assert B.run_auto_backup(settings, NOW) is None
    assert B.last_status(settings)["ok"] is False
    assert B.auto_backup_due(settings, NOW)  # tries again next start


def test_config_section(tmp_path):
    (tmp_path / "config.local.toml").write_text(
        "[backup]\nauto = false\nretention = 3\n", encoding="utf-8")
    s = ensure_data_folders(tmp_path / "d", repo_root=tmp_path)
    assert (s.backup.enabled, s.backup.retention) == (False, 3)
    (tmp_path / "config.local.toml").write_text("[backup]\nretention = 0\nauto = 'x'\n", encoding="utf-8")
    s = ensure_data_folders(tmp_path / "d", repo_root=tmp_path)
    assert (s.backup.enabled, s.backup.retention) == (True, 14)
