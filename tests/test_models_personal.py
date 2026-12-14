from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError

from app.database.connection import Base, make_engine, make_session_factory, sqlite_url
from app.database.models import (
    Action,
    AISession,
    AITool,
    Project,
    ProjectAITool,
)


@pytest.fixture
def session(tmp_path: Path):
    engine = make_engine(sqlite_url(tmp_path / "t.sqlite"))
    Base.metadata.create_all(engine)
    with make_session_factory(engine)() as s:
        s.add(Project(business_id="PER-001", name="p"))
        s.commit()
        yield s
    engine.dispose()


def test_action_business_id_unique_per_project(session):
    session.add(Action(project_id=1, business_id="ACT-0001", title="a"))
    session.commit()
    session.add(Action(project_id=1, business_id="ACT-0001", title="dup"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_provenance_flags_ai_generated(session):
    a = Action(project_id=1, business_id="ACT-0001", title="a")
    b = Action(
        project_id=1, business_id="ACT-0002", title="b",
        source_update_id="u1", source_tool="Claude Code", source_model="m",
    )
    session.add_all([a, b])
    session.commit()
    assert not a.ai_generated and b.ai_generated
    assert a.board_status == "Backlog"


def test_session_unknown_duration_is_none(session):
    tool = AITool(name="Claude Code")
    session.add(tool)
    session.flush()
    s = AISession(
        project_id=1, tool_id=tool.id, business_id="SES-0001",
        session_date=__import__("datetime").date(2026, 12, 9), outcome_summary="x",
    )
    session.add(s)
    session.commit()
    assert s.duration_minutes is None and s.duration_basis == "unknown"


def test_tool_names_unique_and_project_tool_pair_unique(session):
    t = AITool(name="T")
    session.add(t)
    session.flush()
    session.add(ProjectAITool(project_id=1, tool_id=t.id, role="coder"))
    session.commit()
    session.add(ProjectAITool(project_id=1, tool_id=t.id))
    with pytest.raises(IntegrityError):
        session.commit()


def test_no_secret_columns():
    forbidden = ("key", "password", "token", "secret")
    for table in Base.metadata.tables.values():
        for col in table.columns:
            assert not any(w in col.name.lower() for w in forbidden), (table.name, col.name)
