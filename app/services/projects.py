"""Project use cases: create, update, archive, reopen, list (PRJ-001..004, PRJ-009, PAI-001..004)."""
from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app import domain
from app.database.connection import utcnow
from app.database.models import Project, ProjectSettings
from app.database.repositories import base
from app.services.audit import record_change
from app.services.errors import NotFoundError, ValidationError

AUDITED_FIELDS = ("status", "priority", "start_date", "target_date", "track", "data_classification")
EDITABLE_FIELDS = (
    "name", "goal", "definition_of_done", "category", "priority", "status", "next_action",
    "start_date", "target_date", "track", "data_classification",
)


def _check_choice(label: str, value: str, allowed: tuple[str, ...]) -> None:
    if value not in allowed:
        raise ValidationError(f"{label} must be one of {', '.join(allowed)} (got {value!r})")


def _check_dates(start: date | None, target: date | None) -> None:
    if start and target and target < start:
        raise ValidationError("target_date must not be before start_date")


def validate_project_fields(values: dict[str, Any]) -> None:
    if "name" in values and not (values["name"] or "").strip():
        raise ValidationError("name is required")
    if "track" in values:
        _check_choice("track", values["track"], domain.TRACKS)
    if "data_classification" in values:
        _check_choice("data_classification", values["data_classification"], domain.CLASSIFICATIONS)
    if "priority" in values:
        _check_choice("priority", values["priority"], domain.PRIORITIES)
    if "status" in values:
        _check_choice("status", values["status"], domain.PROJECT_STATUSES)


def next_project_id(session: Session, track: str) -> str:
    prefix = domain.ID_PREFIX[track]
    seq = base.max_sequence(session, Project, prefix) + 1
    return f"{prefix}-{seq:03d}"


def create_project(
    session: Session, *, name: str, track: str = "Personal",
    data_classification: str = "Personal", modules: list[str] | None = None,
    changed_by: str | None = None, **fields: Any,
) -> Project:
    values = {"name": name, "track": track, "data_classification": data_classification, **fields}
    unknown = set(fields) - set(EDITABLE_FIELDS)
    if unknown:
        raise ValidationError(f"unknown project fields: {sorted(unknown)}")
    validate_project_fields(values)
    _check_dates(values.get("start_date"), values.get("target_date"))
    _check_closure(values.get("status"), track, values.get("definition_of_done"))
    if modules is None:
        modules = list(domain.DEFAULT_PERSONAL_MODULES)
    bad = [m for m in modules if m not in domain.MODULES_BY_TRACK[track]]
    if bad:
        raise ValidationError(f"unknown modules: {bad}")
    project = Project(business_id=next_project_id(session, track), **values)
    project.settings = ProjectSettings(enabled_modules=modules)
    base.add(session, project)
    record_change(session, project_id=project.id, entity_type="project", entity_id=project.id,
                  field="status", old=None, new=project.status, changed_by=changed_by)
    return project


def get_project(session: Session, project_id: int) -> Project:
    project = base.get(session, Project, project_id)
    if project is None:
        raise NotFoundError(f"project {project_id} not found")
    return project


def find_by_business_id(session: Session, business_id: str) -> Project | None:
    rows = base.list_where(session, Project, Project.business_id == business_id)
    return rows[0] if rows else None


def update_project(
    session: Session, project_id: int, changed_by: str | None = None, **changes: Any
) -> Project:
    project = get_project(session, project_id)
    unknown = set(changes) - set(EDITABLE_FIELDS)
    if unknown:
        raise ValidationError(f"unknown project fields: {sorted(unknown)}")
    validate_project_fields(changes)
    _check_dates(changes.get("start_date", project.start_date),
                 changes.get("target_date", project.target_date))
    if changes.get("status") == "Completed":
        _check_closure(
            "Completed", changes.get("track", project.track),
            changes.get("definition_of_done", project.definition_of_done))
    for field, new in changes.items():
        old = getattr(project, field)
        if field in AUDITED_FIELDS:
            record_change(session, project_id=project.id, entity_type="project",
                          entity_id=project.id, field=field, old=old, new=new,
                          changed_by=changed_by)
        setattr(project, field, new)
    session.flush()
    return project


def _check_closure(status: str | None, track: str, definition_of_done: str | None) -> None:
    """A personal project may be Completed only with a recorded definition of done (PAI-020)."""
    if status == "Completed" and track == "Personal" and not (definition_of_done or "").strip():
        raise ValidationError("a definition of done is required before completing a project")


def set_modules(session: Session, project_id: int, modules: list[str]) -> Project:
    project = get_project(session, project_id)
    bad = [m for m in modules if m not in domain.MODULES_BY_TRACK[project.track]]
    if bad:
        raise ValidationError(f"unknown modules: {bad}")
    if project.settings is None:
        project.settings = ProjectSettings(enabled_modules=modules)
    else:
        project.settings.enabled_modules = list(modules)
    session.flush()
    return project


def enabled_modules(project: Project) -> list[str]:
    return list(project.settings.enabled_modules) if project.settings else []


def archive_project(session: Session, project_id: int, changed_by: str | None = None) -> Project:
    project = get_project(session, project_id)
    if project.archived_at is None:
        project.archived_at = utcnow()
        record_change(session, project_id=project.id, entity_type="project", entity_id=project.id,
                      field="archived", old="no", new="yes", changed_by=changed_by)
        session.flush()
    return project


def reopen_project(session: Session, project_id: int, changed_by: str | None = None) -> Project:
    project = get_project(session, project_id)
    if project.archived_at is not None:
        project.archived_at = None
        record_change(session, project_id=project.id, entity_type="project", entity_id=project.id,
                      field="archived", old="yes", new="no", changed_by=changed_by)
        session.flush()
    return project


def list_projects(
    session: Session, *, track: str | None = None, status: str | None = None,
    category: str | None = None, data_classification: str | None = None,
    include_archived: bool = False,
) -> list[Project]:
    conditions = []
    if track:
        conditions.append(Project.track == track)
    if status:
        conditions.append(Project.status == status)
    if category:
        conditions.append(Project.category == category)
    if data_classification:
        conditions.append(Project.data_classification == data_classification)
    if not include_archived:
        conditions.append(Project.archived_at.is_(None))
    return base.list_where(session, Project, *conditions, order_by=(Project.business_id,))


def module_enabled(project: Project, module: str) -> bool:
    """Whether a register module is shown for the project (PAI-002, AT-017)."""
    return module in enabled_modules(project)
