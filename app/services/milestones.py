"""Lightweight milestones for personal projects (PAI-012)."""
from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app import domain
from app.database.models import Milestone
from app.database.repositories import base
from app.services import registers as reg
from app.services.audit import record_change
from app.services.errors import NotFoundError, ValidationError
from app.services.projects import get_project

FIELDS = ("name", "status", "start_date", "target_date", "achieved_on")


def _check(values: dict[str, Any]) -> None:
    if "name" in values and not (values["name"] or "").strip():
        raise ValidationError("name is required")
    status = values.get("status")
    if status is not None and status not in domain.MILESTONE_STATUSES:
        raise ValidationError(f"status must be one of {', '.join(domain.MILESTONE_STATUSES)}")
    start, target = values.get("start_date"), values.get("target_date")
    if start and target and start > target:
        raise ValidationError("start date must not be after the target date")


def find_by_name(session: Session, project_id: int, name: str) -> Milestone | None:
    for m in list_milestones(session, project_id, include_archived=True):
        if m.name.strip().lower() == name.strip().lower():
            return m
    return None


def create_milestone(session: Session, project_id: int, name: str, **fields: Any) -> Milestone:
    bad = set(fields) - set(FIELDS) - set(reg.PROVENANCE)
    if bad:
        raise ValidationError(f"unknown fields: {sorted(bad)}")
    get_project(session, project_id)
    _check({"name": name, **fields})
    if find_by_name(session, project_id, name):
        raise ValidationError(f"milestone {name!r} already exists in this project")
    record = reg._create(session, Milestone, "MIL", project_id, name=name.strip(), **fields)
    if record.status == "Achieved" and record.achieved_on is None:
        record.achieved_on = date.today()
    return record


def update_milestone(session: Session, milestone_id: int, changed_by: str | None = None,
                     **changes: Any) -> Milestone:
    m = base.get(session, Milestone, milestone_id)
    if m is None:
        raise NotFoundError(f"milestone {milestone_id} not found")
    bad = set(changes) - set(FIELDS)
    if bad:
        raise ValidationError(f"unknown fields: {sorted(bad)}")
    _check({"start_date": m.start_date, "target_date": m.target_date, **changes})
    for field, new in changes.items():
        old = getattr(m, field)
        if field in ("status", "start_date", "target_date"):
            record_change(session, project_id=m.project_id, entity_type="milestone",
                          entity_id=m.id, field=field, old=old, new=new, changed_by=changed_by)
        setattr(m, field, new)
    if changes.get("status") == "Achieved" and m.achieved_on is None:
        m.achieved_on = date.today()
    if changes.get("status") and changes["status"] != "Achieved":
        m.achieved_on = None
    session.flush()
    return m


def list_milestones(session: Session, project_id: int | None = None,
                    include_archived: bool = False) -> list[Milestone]:
    return reg._list(session, Milestone, project_id, include_archived, (Milestone.business_id,))


def is_overdue(m: Milestone, today: date) -> bool:
    """Open milestone whose target date has passed. No target date: never overdue."""
    return (m.archived_at is None and m.target_date is not None
            and m.status in ("Planned", "In progress") and m.target_date < today)
