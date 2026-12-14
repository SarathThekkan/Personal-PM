"""Sticky notes: one free-text note per project. Note text is private: it is not exported,
audited or logged."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.connection import utcnow
from app.database.models import ProjectNote
from app.database.repositories import base
from app.services import projects as project_service


def get_note(session: Session, project_id: int) -> str:
    row = base.get(session, ProjectNote, project_id)
    return row.text if row else ""


def save_note(session: Session, project_id: int, text: str) -> ProjectNote:
    project_service.get_project(session, project_id)  # raises NotFoundError
    row = base.get(session, ProjectNote, project_id)
    if row is None:
        return base.add(session, ProjectNote(project_id=project_id, text=text, updated_at=utcnow()))
    row.text, row.updated_at = text, utcnow()
    session.flush()
    return row
