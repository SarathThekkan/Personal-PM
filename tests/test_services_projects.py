from datetime import date

import pytest
from sqlalchemy import select

from app.database.models import AuditLog
from app.services import projects as P
from app.services.errors import NotFoundError, ValidationError


def test_ids_sequence(session):
    a = P.create_project(session, name="a")
    b = P.create_project(session, name="b")
    assert (a.business_id, b.business_id) == ("PER-001", "PER-002")


def test_personal_defaults(session):
    p = P.create_project(session, name="a")
    mods = P.enabled_modules(p)
    assert "actions" in mods and "procurement" not in mods


def test_validation(session):
    with pytest.raises(ValidationError):
        P.create_project(session, name=" ")
    with pytest.raises(ValidationError):
        P.create_project(session, name="x", track="Other")
    with pytest.raises(ValidationError):
        P.create_project(session, name="x", status="Nope")
    with pytest.raises(ValidationError):
        P.create_project(session, name="x", start_date=date(2026, 5, 2), target_date=date(2026, 5, 1))
    with pytest.raises(ValidationError):
        P.create_project(session, name="x", modules=["nope"])
    with pytest.raises(ValidationError):
        P.create_project(session, name="x", bogus=1)


def test_status_and_date_changes_are_audited(session):
    p = P.create_project(session, name="a")
    P.update_project(session, p.id, status="Active", target_date=date(2027, 1, 1), name="renamed")
    rows = list(session.scalars(select(AuditLog).where(AuditLog.project_id == p.id)))
    fields = {(r.field, r.old_value, r.new_value) for r in rows}
    assert ("status", "Idea", "Active") in fields
    assert ("target_date", None, "2027-01-01") in fields
    assert not any(r.field == "name" for r in rows)


def test_unchanged_value_not_audited(session):
    p = P.create_project(session, name="a")
    n = len(list(session.scalars(select(AuditLog))))
    P.update_project(session, p.id, status="Idea")
    assert len(list(session.scalars(select(AuditLog)))) == n


def test_archive_and_reopen_filtering(session):
    a = P.create_project(session, name="a")
    P.create_project(session, name="b", category="hobby", status="Active")
    P.archive_project(session, a.id)
    assert [p.name for p in P.list_projects(session)] == ["b"]
    assert len(P.list_projects(session, include_archived=True)) == 2
    P.reopen_project(session, a.id)
    assert len(P.list_projects(session)) == 2
    assert [p.name for p in P.list_projects(session, status="Active")] == ["b"]
    assert [p.name for p in P.list_projects(session, category="hobby")] == ["b"]


def test_archived_id_not_reused(session):
    a = P.create_project(session, name="a")
    P.archive_project(session, a.id)
    assert P.create_project(session, name="b").business_id == "PER-002"


def test_not_found(session):
    with pytest.raises(NotFoundError):
        P.get_project(session, 99)
