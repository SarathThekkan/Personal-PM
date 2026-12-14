from pathlib import Path

import pytest

from app.database.connection import Base, make_engine, make_session_factory, sqlite_url


@pytest.fixture
def session(tmp_path: Path):
    engine = make_engine(sqlite_url(tmp_path / "t.sqlite"))
    Base.metadata.create_all(engine)
    with make_session_factory(engine)() as s:
        yield s
    engine.dispose()
