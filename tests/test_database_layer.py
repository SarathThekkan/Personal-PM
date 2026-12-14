from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import ForeignKey, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.database.connection import (
    CommonFields,
    make_engine,
    make_session_factory,
    sqlite_url,
)


class Base(DeclarativeBase):  # separate registry: keeps test tables out of app metadata
    pass


class Parent(CommonFields, Base):
    __tablename__ = "t_parent"
    name: Mapped[str] = mapped_column()


class Child(CommonFields, Base):
    __tablename__ = "t_child"
    parent_id: Mapped[int] = mapped_column(ForeignKey("t_parent.id"))


@pytest.fixture
def factory(tmp_path: Path):
    engine = make_engine(sqlite_url(tmp_path / "t.sqlite"))
    Base.metadata.create_all(engine, tables=[Parent.__table__, Child.__table__])
    yield make_session_factory(engine)
    engine.dispose()


def test_foreign_keys_pragma_on(factory):
    with factory() as s:
        assert s.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_fk_enforced(factory):
    with factory() as s, pytest.raises(IntegrityError):
        s.add(Child(parent_id=999))
        s.commit()


def test_timestamps_set_and_updated(factory):
    with factory() as s:
        p = Parent(name="a")
        s.add(p)
        s.commit()
        assert isinstance(p.created_at, datetime)
        assert p.updated_at is not None
        assert p.archived_at is None
        first = p.updated_at
        p.name = "b"
        s.commit()
        assert p.updated_at >= first


def test_sqlite_url_creates_parent_folder(tmp_path: Path):
    url = sqlite_url(tmp_path / "sub" / "x.sqlite")
    assert url.startswith("sqlite:///")
    assert (tmp_path / "sub").is_dir()
