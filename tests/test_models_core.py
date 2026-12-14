from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError

from app.database.connection import Base, make_engine, make_session_factory, sqlite_url
from app.database.models import AuditLog, Project, ProjectSettings


@pytest.fixture
def session(tmp_path: Path):
    engine = make_engine(sqlite_url(tmp_path / "t.sqlite"))
    Base.metadata.create_all(engine)
    with make_session_factory(engine)() as s:
        yield s
    engine.dispose()


def test_project_defaults_and_settings(session):
    p = Project(business_id="PER-001", name="Personal PM build")
    p.settings = ProjectSettings(enabled_modules=["actions", "ai_sessions"])
    session.add(p)
    session.commit()
    assert p.track == "Personal"
    assert p.data_classification == "Personal"
    assert p.status == "Idea"
    assert p.definition_of_done is None  # unknown stays None (SRS 5.8)
    assert p.settings.enabled_modules == ["actions", "ai_sessions"]


def test_business_id_unique(session):
    session.add(Project(business_id="PER-001", name="a"))
    session.commit()
    session.add(Project(business_id="PER-001", name="b"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_audit_log_requires_valid_project(session):
    session.add(AuditLog(project_id=42, entity_type="project", field="status"))
    with pytest.raises(IntegrityError):
        session.commit()
