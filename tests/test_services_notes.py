"""Sticky notes: one per project, never exported or audited."""
import pytest
from sqlalchemy import select

from app.database.models import AuditLog, ProjectNote
from app.services import export
from app.services import notes as N
from app.services import projects as P
from app.services.errors import NotFoundError


def test_missing_note_is_empty_text(session):
    p = P.create_project(session, name="p")
    assert N.get_note(session, p.id) == ""


def test_save_updates_in_place_and_is_per_project(session):
    a, b = P.create_project(session, name="a"), P.create_project(session, name="b")
    first = N.save_note(session, a.id, "buy hose").updated_at
    second = N.save_note(session, a.id, "buy hose and clips").updated_at
    N.save_note(session, b.id, "other")
    assert N.get_note(session, a.id) == "buy hose and clips" and N.get_note(session, b.id) == "other"
    assert len(session.scalars(select(ProjectNote)).all()) == 2 and second >= first


def test_clearing_a_note_is_saved(session):
    p = P.create_project(session, name="p")
    N.save_note(session, p.id, "x")
    N.save_note(session, p.id, "")
    assert N.get_note(session, p.id) == ""


def test_unknown_project_is_rejected(session):
    with pytest.raises(NotFoundError):
        N.save_note(session, 999, "x")


def test_note_text_is_not_exported_or_audited(session):
    p = P.create_project(session, name="p")
    N.save_note(session, p.id, "PRIVATE-NOTE-MARKER")
    for frame in export.export_all(session).values():
        assert "PRIVATE-NOTE-MARKER" not in frame.to_csv()
    assert not [r for r in session.scalars(select(AuditLog)) if "MARKER" in str(r.new_value)]
