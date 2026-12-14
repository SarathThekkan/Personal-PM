"""Database wiring: nothing may keep the file open, or a restore fails on Windows."""
import os
import shutil
import threading
import time

import pytest

from app.services import projects as P
from app.utils import runtime


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSONAL_PM_DATA_DIR", str(tmp_path / "data"))
    runtime.reset_database_cache()
    yield
    runtime.reset_database_cache()


def test_pages_loading_together_build_one_engine(monkeypatch):
    built, real_upgrade, real_engine = [], runtime.upgrade_database, runtime.make_engine

    def slow_upgrade(settings):
        time.sleep(0.2)
        real_upgrade(settings)

    def counting_engine(url):
        built.append(url)
        return real_engine(url)

    monkeypatch.setattr(runtime, "upgrade_database", slow_upgrade)
    monkeypatch.setattr(runtime, "make_engine", counting_engine)
    threads = [threading.Thread(target=lambda: runtime._factory_for(runtime.get_settings()))
               for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(built) == 1


def test_database_file_can_be_replaced_after_sessions_close(tmp_path):
    with runtime.db_session() as s:
        P.create_project(s, name="p")
    path = runtime.get_settings().database_path
    copy = tmp_path / "copy.sqlite"
    shutil.copy(path, copy)
    os.replace(copy, path)  # raises PermissionError on Windows while a connection is pooled
