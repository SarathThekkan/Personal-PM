"""Shared runtime wiring for the UI: settings, database, per-run sessions."""
from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, ensure_data_folders, resolve_data_dir
from app.database.connection import make_engine, make_session_factory, sqlite_url
from app.integrations.backup import upgrade_database

_FACTORIES: dict[str, sessionmaker] = {}
_LOCK = threading.Lock()  # pages can load at the same time; upgrade and build the engine once


def _factory_for(settings: Settings) -> sessionmaker:
    db_path = str(settings.database_path)
    with _LOCK:
        if db_path not in _FACTORIES:
            upgrade_database(settings)  # backs up first when a migration is pending (T20)
            _FACTORIES[db_path] = make_session_factory(make_engine(sqlite_url(Path(db_path))))
        return _FACTORIES[db_path]


def reset_database_cache() -> None:
    """Close all pooled connections (needed before the database file is replaced)."""
    for factory in _FACTORIES.values():
        factory.kw["bind"].dispose()
    _FACTORIES.clear()


def get_settings() -> Settings:
    return ensure_data_folders(resolve_data_dir())


@contextmanager
def db_session() -> Iterator[Session]:
    """One transaction: commit on success, roll back on error."""
    settings = get_settings()
    session = _factory_for(settings)()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
