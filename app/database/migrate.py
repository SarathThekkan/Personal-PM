"""Run Alembic migrations programmatically."""
from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCRIPTS = REPO_ROOT / "app" / "database" / "migrations"


class MigrationError(RuntimeError):
    """A migration could not be applied; the message tells the user what to do."""


def alembic_config(url: str, script_location: Path | None = None) -> Config:
    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(script_location or DEFAULT_SCRIPTS))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def upgrade_to_head(url: str, script_location: Path | None = None) -> None:
    command.upgrade(alembic_config(url, script_location), "head")


def has_user_data(db_path: Path) -> bool:
    """True when the SQLite file exists and already contains tables."""
    if not Path(db_path).exists():
        return False
    con = sqlite3.connect(db_path)
    try:
        return con.execute("select count(*) from sqlite_master where type='table'").fetchone()[0] > 0
    finally:
        con.close()


def pending_revisions(url: str, script_location: Path | None = None) -> list[str]:
    """Revision IDs that `upgrade head` would apply, oldest first."""
    script = ScriptDirectory.from_config(alembic_config(url, script_location))
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            current = MigrationContext.configure(conn).get_current_revision()
    finally:
        engine.dispose()
    revisions = [r.revision for r in script.iterate_revisions("head", current or "base")]
    return list(reversed(revisions))


def safe_upgrade(
    url: str, db_path: Path, backup: Callable[[], Path], script_location: Path | None = None
) -> None:
    """Upgrade to head. If an existing database has pending migrations, `backup()` runs first
    (it returns the backup path); a failing backup or migration raises MigrationError."""
    path = None
    if has_user_data(db_path) and pending_revisions(url, script_location):
        try:
            path = backup()
        except Exception as exc:
            raise MigrationError(
                f"Database upgrade was not started because the safety backup failed: {exc}"
            ) from exc
    try:
        upgrade_to_head(url, script_location)
    except Exception as exc:
        where = f" Your data was backed up first: {path}." if path else ""
        raise MigrationError(
            f"Database upgrade failed: {exc}.{where} Nothing further was changed; restore "
            "that backup from Export and backup if the database looks wrong."
        ) from exc
