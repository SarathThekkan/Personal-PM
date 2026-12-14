"""Backup, automatic backup and restore (SRS BAK-001..006).

A backup is a zip in `backups/` (separate from the live database) holding a consistent
snapshot of the SQLite database, the project files folder and a manifest. Restore checks
the archive, takes a safety backup of the current state first, and refuses without explicit
confirmation.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.config import Settings
from app.database.connection import sqlite_url, utcnow
from app.database.migrate import safe_upgrade, upgrade_to_head

DB_ENTRY = "database/personal_pm.sqlite"
MANIFEST = "manifest.json"
FORMAT = "pm-backup/1"


class BackupError(RuntimeError):
    """A backup or restore failed; the message says why. Live data is left unchanged."""


@dataclass
class BackupInfo:
    path: Path
    size_bytes: int
    project_files: int
    created_at: str


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _snapshot_db(source: Path, dest: Path) -> None:
    """Consistent copy using SQLite's online backup API (safe while the app is running)."""
    src = sqlite3.connect(f"file:{source.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(dest)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


STATUS_FILE = "status.json"


def record_status(settings: Settings, ok: bool, message: str) -> None:
    """Remember the latest backup result so the app can raise a backup alert (SRS 10)."""
    try:
        settings.backups_dir.mkdir(parents=True, exist_ok=True)
        (settings.backups_dir / STATUS_FILE).write_text(json.dumps({
            "ok": ok, "message": message,
            "at": utcnow().isoformat(timespec="seconds") + "Z"}), encoding="utf-8")
    except OSError:
        pass


def last_status(settings: Settings) -> dict | None:
    try:
        return json.loads((settings.backups_dir / STATUS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def create_backup(settings: Settings, label: str = "backup") -> BackupInfo:
    try:
        info = _create_backup(settings, label)
    except BackupError as exc:
        record_status(settings, False, str(exc))
        raise
    record_status(settings, True, f"created {info.path.name}")
    return info


def _create_backup(settings: Settings, label: str) -> BackupInfo:
    db = settings.database_path
    if not db.exists():
        raise BackupError(f"database not found at {db}")
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    stamp = utcnow().strftime("%Y%m%dT%H%M%S%f")
    target = settings.backups_dir / f"pm_{label}_{stamp}.zip"
    partial = target.with_suffix(".zip.partial")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            snap = Path(tmp) / "snapshot.sqlite"
            _snapshot_db(db, snap)
            files = [p for p in settings.projects_dir.rglob("*") if p.is_file()] \
                if settings.projects_dir.exists() else []
            manifest = {
                "format": FORMAT, "created_at": utcnow().isoformat(timespec="seconds") + "Z",
                "database_sha256": _sha256(snap), "project_files": len(files),
            }
            with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.write(snap, DB_ENTRY)
                for f in files:
                    zf.write(f, "projects/" + f.relative_to(settings.projects_dir).as_posix())
                zf.writestr(MANIFEST, json.dumps(manifest, indent=2))
        os.replace(partial, target)
    except (OSError, sqlite3.Error, zipfile.BadZipFile) as exc:
        partial.unlink(missing_ok=True)
        raise BackupError(f"backup failed: {exc}") from exc
    return BackupInfo(target, target.stat().st_size, len(files), manifest["created_at"])


def _auto_backups(settings: Settings) -> list[Path]:
    return sorted(settings.backups_dir.glob("pm_auto_*.zip"))  # oldest first


def _stamp(path: Path) -> datetime:
    return datetime.strptime(path.stem.split("_")[-1], "%Y%m%dT%H%M%S%f")


def auto_backup_due(settings: Settings, now: datetime | None = None) -> bool:
    """Due when enabled, the database exists, no automatic backup was made today (UTC) and
    the data changed since the newest one."""
    now = now or utcnow()
    if not settings.backup.enabled or not settings.database_path.exists():
        return False
    existing = _auto_backups(settings)
    if not existing:
        return True
    newest = _stamp(existing[-1])
    if newest.date() == now.date():
        return False
    changed = datetime.fromtimestamp(settings.database_path.stat().st_mtime, UTC)
    return changed.replace(tzinfo=None) > newest


def prune_auto_backups(settings: Settings) -> list[Path]:
    """Delete the oldest automatic backups beyond the retention count. Manual,
    pre-migration and pre-restore backups are never touched."""
    old = _auto_backups(settings)[:-settings.backup.retention]
    removed = []
    for path in old:
        try:
            path.unlink()
            removed.append(path)
        except OSError:
            pass
    return removed


def run_auto_backup(settings: Settings, now: datetime | None = None) -> BackupInfo | None:
    """Take the automatic backup if due. Never raises: a failure is recorded and shows up
    as a backup alert."""
    if not auto_backup_due(settings, now):
        return None
    try:
        info = create_backup(settings, "auto")
    except BackupError:
        return None
    prune_auto_backups(settings)
    return info


def list_backups(settings: Settings) -> list[Path]:
    """Newest first, by the time in the name (the label would otherwise decide the order)."""
    return sorted(settings.backups_dir.glob("pm_*.zip"),
                  key=lambda p: p.stem.split("_")[-1], reverse=True)


def _safe_members(zf: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    members = []
    for info in zf.infolist():
        name = info.filename
        if name.startswith(("/", "\\")) or ".." in Path(name).parts or ":" in name:
            raise BackupError(f"unsafe path in backup: {name!r}")
        if info.is_dir():
            continue
        if name != MANIFEST and name != DB_ENTRY and not name.startswith("projects/"):
            raise BackupError(f"unexpected entry in backup: {name!r}")
        members.append(info)
    return members


def verify_backup(path: Path) -> dict:
    """Check structure, checksum and SQLite integrity. Returns the manifest."""
    try:
        with zipfile.ZipFile(path) as zf:
            members = _safe_members(zf)
            names = {m.filename for m in members}
            if MANIFEST not in names or DB_ENTRY not in names:
                raise BackupError("not a Personal PM backup (manifest or database missing)")
            manifest = json.loads(zf.read(MANIFEST))
            if manifest.get("format") != FORMAT:
                raise BackupError(f"unsupported backup format {manifest.get('format')!r}")
            with tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / "check.sqlite"
                db.write_bytes(zf.read(DB_ENTRY))
                if _sha256(db) != manifest.get("database_sha256"):
                    raise BackupError("database checksum does not match the manifest")
                conn = sqlite3.connect(db)
                try:
                    result = conn.execute("PRAGMA integrity_check").fetchone()
                finally:
                    conn.close()
                if not result or result[0] != "ok":
                    raise BackupError("database in the backup failed the integrity check")
            return manifest
    except (zipfile.BadZipFile, json.JSONDecodeError, KeyError) as exc:
        raise BackupError(f"backup file is damaged: {exc}") from exc


def restore_backup(
    settings: Settings, path: Path, *, confirm: bool,
    before_replace: Callable[[], None] = lambda: None,
) -> BackupInfo:
    """Replace the live database and project files with the backup's content.

    `confirm` must be True. A safety backup of the current state is made first. Call sites
    pass `before_replace` to close open database connections.
    """
    if not confirm:
        raise BackupError("restore needs explicit confirmation; it replaces current data")
    verify_backup(path)
    safety = create_backup(settings, label="pre_restore") if settings.database_path.exists() \
        else None
    staging = Path(tempfile.mkdtemp(prefix="pm_restore_", dir=settings.data_dir))
    try:
        with zipfile.ZipFile(path) as zf:
            members = _safe_members(zf)
            for info in members:
                dest = staging / info.filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, dest.open("wb") as out:
                    shutil.copyfileobj(src, out)
        before_replace()
        settings.database_path.parent.mkdir(parents=True, exist_ok=True)
        for suffix in ("-wal", "-shm", "-journal"):
            Path(str(settings.database_path) + suffix).unlink(missing_ok=True)
        os.replace(staging / DB_ENTRY, settings.database_path)
        new_projects = staging / "projects"
        if settings.projects_dir.exists():
            shutil.rmtree(settings.projects_dir)
        if new_projects.exists():
            shutil.move(str(new_projects), str(settings.projects_dir))
        else:
            settings.projects_dir.mkdir(parents=True, exist_ok=True)
        upgrade_to_head(sqlite_url(settings.database_path))
    except (OSError, sqlite3.Error) as exc:
        where = f" Your previous data is saved in {safety.path}." if safety else ""
        raise BackupError(f"restore failed: {exc}.{where}") from exc
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    manifest = json.loads(zipfile.ZipFile(path).read(MANIFEST))
    return BackupInfo(path, path.stat().st_size, manifest.get("project_files", 0),
                      manifest.get("created_at", ""))


def upgrade_database(settings: Settings, script_location: Path | None = None) -> None:
    """Create or upgrade the database, taking a `pre_migration` backup first when an existing
    database has pending migrations (SRS 14.3 rule 3)."""
    safe_upgrade(
        sqlite_url(settings.database_path), settings.database_path,
        lambda: create_backup(settings, label="pre_migration").path, script_location,
    )
