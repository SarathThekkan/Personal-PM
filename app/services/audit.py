from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.database.models import AuditLog
from app.database.repositories.base import add


def _text(value: Any) -> str | None:
    return None if value is None else str(value)


def record_change(
    session: Session, *, project_id: int | None, entity_type: str, entity_id: int | None,
    field: str, old: Any, new: Any, changed_by: str | None = None,
) -> AuditLog | None:
    """Write an audit entry when old and new differ."""
    if _text(old) == _text(new):
        return None
    return add(session, AuditLog(
        project_id=project_id, entity_type=entity_type, entity_id=entity_id, field=field,
        old_value=_text(old), new_value=_text(new), changed_by=changed_by,
    ))
