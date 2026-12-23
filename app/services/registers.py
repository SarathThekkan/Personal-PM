"""Register use cases for personal-track records (actions, decisions, lessons, tools,
sessions, links, outputs). Business IDs are unique per project (SRS 6.4); records are
archived, never deleted."""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from sqlalchemy.orm import Session

from app import domain
from app.database.connection import utcnow
from app.database.models import (
    Action,
    AIOutput,
    AISession,
    AITool,
    Decision,
    ExternalLink,
    LessonLearned,
    ProjectAITool,
)
from app.database.repositories import base
from app.services.audit import record_change
from app.services.errors import NotFoundError, ValidationError
from app.services.projects import get_project

PROVENANCE = ("source_update_id", "source_tool", "source_model")


def _require(value: str | None, label: str) -> str:
    if value is None or not str(value).strip():
        raise ValidationError(f"{label} is required")
    return str(value).strip()


def _choice(label: str, value: str | None, allowed: tuple[str, ...]) -> None:
    if value is not None and value not in allowed:
        raise ValidationError(f"{label} must be one of {', '.join(allowed)} (got {value!r})")


def _unknown(fields: dict[str, Any], allowed: tuple[str, ...]) -> None:
    bad = set(fields) - set(allowed) - set(PROVENANCE)
    if bad:
        raise ValidationError(f"unknown fields: {sorted(bad)}")


def next_business_id(session: Session, model: Any, prefix: str, project_id: int) -> str:
    seq = base.max_sequence(session, model, prefix, model.project_id == project_id) + 1
    return f"{prefix}-{seq:04d}"


def _create(session: Session, model_cls: Any, prefix: str, project_id: int, /,
            **fields: Any) -> Any:
    get_project(session, project_id)
    record = model_cls(
        project_id=project_id,
        business_id=next_business_id(session, model_cls, prefix, project_id),
        **fields,
    )
    return base.add(session, record)


def archive_record(session: Session, record: Any) -> Any:
    if record.archived_at is None:
        record.archived_at = utcnow()
        session.flush()
    return record


def restore_record(session: Session, record: Any) -> Any:
    record.archived_at = None
    session.flush()
    return record


def _list(session: Session, model: Any, project_id: int | None, include_archived: bool,
          order: Any) -> list:
    conditions = []
    if project_id is not None:
        conditions.append(model.project_id == project_id)
    if not include_archived:
        conditions.append(model.archived_at.is_(None))
    return base.list_where(session, model, *conditions, order_by=order)


# ---- Actions ------------------------------------------------------------------------------

ACTION_FIELDS = ("title", "description", "board_status", "owner", "due_date", "priority",
                 "closure_evidence")


def _done_at(day: date | None) -> datetime:
    """Completion time: now, or noon of an earlier `day` for work recorded afterwards."""
    now = utcnow()
    return now if day is None or day >= now.date() else datetime.combine(day, time(12))


def create_action(session: Session, project_id: int, title: str,
                  completed_on: date | None = None, **fields: Any) -> Action:
    _unknown(fields, ACTION_FIELDS)
    title = _require(title, "title")
    _choice("board_status", fields.get("board_status"), domain.BOARD_STATUSES)
    _choice("priority", fields.get("priority"), domain.PRIORITIES)
    action = _create(session, Action, "ACT", project_id, title=title, **fields)
    if action.board_status == "Done":
        action.completed_at = _done_at(completed_on)
    return action


def update_action(session: Session, action_id: int, changed_by: str | None = None,
                  completed_on: date | None = None, **changes: Any) -> Action:
    action = base.get(session, Action, action_id)
    if action is None:
        raise NotFoundError(f"action {action_id} not found")
    _unknown(changes, ACTION_FIELDS)
    if "title" in changes:
        changes["title"] = _require(changes["title"], "title")
    _choice("board_status", changes.get("board_status"), domain.BOARD_STATUSES)
    _choice("priority", changes.get("priority"), domain.PRIORITIES)
    for field, new in changes.items():
        old = getattr(action, field)
        if field in ("board_status", "due_date"):
            record_change(session, project_id=action.project_id, entity_type="action",
                          entity_id=action.id, field=field, old=old, new=new,
                          changed_by=changed_by)
        setattr(action, field, new)
    if "board_status" in changes:
        action.completed_at = _done_at(completed_on) if action.board_status == "Done" else None
    session.flush()
    return action


def list_actions(session: Session, project_id: int | None = None,
                 include_archived: bool = False) -> list[Action]:
    return _list(session, Action, project_id, include_archived, (Action.business_id,))


# ---- Decisions and lessons ------------------------------------------------------------------

DECISION_FIELDS = ("decision", "rationale", "ai_input", "decided_on")


def create_decision(session: Session, project_id: int, decision: str, **fields: Any) -> Decision:
    _unknown(fields, DECISION_FIELDS)
    return _create(session, Decision, "DEC", project_id,
                   decision=_require(decision, "decision"), **fields)


def update_decision(session: Session, decision_id: int, **changes: Any) -> Decision:
    record = base.get(session, Decision, decision_id)
    if record is None:
        raise NotFoundError(f"decision {decision_id} not found")
    _unknown(changes, DECISION_FIELDS)
    if "decision" in changes:
        changes["decision"] = _require(changes["decision"], "decision")
    for field, value in changes.items():
        setattr(record, field, value)
    session.flush()
    return record


def list_decisions(session: Session, project_id: int | None = None,
                   include_archived: bool = False) -> list[Decision]:
    return _list(session, Decision, project_id, include_archived, (Decision.business_id,))


LESSON_FIELDS = ("lesson", "category", "recorded_on")


def create_lesson(session: Session, project_id: int, lesson: str, **fields: Any) -> LessonLearned:
    _unknown(fields, LESSON_FIELDS)
    return _create(session, LessonLearned, "LES", project_id,
                   lesson=_require(lesson, "lesson"), **fields)


def list_lessons(session: Session, project_id: int | None = None,
                 include_archived: bool = False) -> list[LessonLearned]:
    return _list(session, LessonLearned, project_id, include_archived, (LessonLearned.id,))


# ---- AI tools -------------------------------------------------------------------------------

TOOL_FIELDS = ("vendor", "tool_type", "plan_tier", "monthly_cost", "renewal_date",
               "data_handling_notes")


def create_tool(session: Session, name: str, **fields: Any) -> AITool:
    _unknown(fields, TOOL_FIELDS)
    name = _require(name, "name")
    _choice("tool_type", fields.get("tool_type"), domain.TOOL_TYPES)
    cost = fields.get("monthly_cost")
    if cost is not None and cost < 0:
        raise ValidationError("monthly_cost must not be negative")
    if find_tool(session, name) is not None:
        raise ValidationError(f"tool {name!r} already exists")
    return base.add(session, AITool(name=name, **fields))


def find_tool(session: Session, name: str) -> AITool | None:
    rows = base.list_where(session, AITool, AITool.name == name.strip())
    return rows[0] if rows else None


def get_or_create_tool(session: Session, name: str) -> AITool:
    return find_tool(session, name) or create_tool(session, name)


def update_tool(session: Session, tool_id: int, **changes: Any) -> AITool:
    tool = base.get(session, AITool, tool_id)
    if tool is None:
        raise NotFoundError(f"tool {tool_id} not found")
    _unknown(changes, TOOL_FIELDS)
    _choice("tool_type", changes.get("tool_type"), domain.TOOL_TYPES)
    for field, value in changes.items():
        setattr(tool, field, value)
    session.flush()
    return tool


def list_tools(session: Session, include_archived: bool = False) -> list[AITool]:
    conditions = [] if include_archived else [AITool.archived_at.is_(None)]
    return base.list_where(session, AITool, *conditions, order_by=(AITool.name,))


def set_project_tool(session: Session, project_id: int, tool_id: int,
                     role: str | None = None) -> ProjectAITool:
    """Record that a project uses a tool, with its role (PAI-006). Idempotent."""
    get_project(session, project_id)
    if base.get(session, AITool, tool_id) is None:
        raise NotFoundError(f"tool {tool_id} not found")
    rows = base.list_where(session, ProjectAITool, ProjectAITool.project_id == project_id,
                           ProjectAITool.tool_id == tool_id)
    if rows:
        link = rows[0]
        link.archived_at = None
        if role is not None:
            link.role = role
        session.flush()
        return link
    return base.add(session, ProjectAITool(project_id=project_id, tool_id=tool_id, role=role))


def list_project_tools(session: Session, project_id: int) -> list[ProjectAITool]:
    return base.list_where(session, ProjectAITool, ProjectAITool.project_id == project_id,
                           ProjectAITool.archived_at.is_(None))


# ---- AI sessions ----------------------------------------------------------------------------

SESSION_FIELDS = ("model", "objective", "duration_minutes", "duration_basis", "follow_up",
                  "conversation_ref")
DURATION_BASES = ("reported", "timestamps", "unknown")


def create_session(session: Session, project_id: int, session_date: date, tool_id: int,
                   outcome_summary: str, **fields: Any) -> AISession:
    """Quick capture needs only date, project, tool and summary (PAI-008)."""
    _unknown(fields, SESSION_FIELDS)
    if base.get(session, AITool, tool_id) is None:
        raise NotFoundError(f"tool {tool_id} not found")
    minutes = fields.get("duration_minutes")
    if minutes is not None and minutes < 0:
        raise ValidationError("duration_minutes must not be negative")
    if minutes is None:
        fields["duration_basis"] = "unknown"
    else:
        fields.setdefault("duration_basis", "reported")
    _choice("duration_basis", fields.get("duration_basis"), DURATION_BASES)
    return _create(session, AISession, "SES", project_id, session_date=session_date,
                   tool_id=tool_id, outcome_summary=_require(outcome_summary, "summary"), **fields)


def list_sessions(session: Session, project_id: int | None = None,
                  include_archived: bool = False) -> list[AISession]:
    return _list(session, AISession, project_id, include_archived,
                 (AISession.session_date.desc(), AISession.id.desc()))


# ---- Links ----------------------------------------------------------------------------------

def find_link(session: Session, project_id: int, link_type: str, target: str) -> ExternalLink | None:
    rows = base.list_where(session, ExternalLink, ExternalLink.project_id == project_id,
                           ExternalLink.link_type == link_type, ExternalLink.target == target)
    return rows[0] if rows else None


def create_link(session: Session, project_id: int, link_type: str, target: str,
                description: str | None = None, **provenance: Any) -> ExternalLink:
    _unknown(provenance, ())
    get_project(session, project_id)
    _choice("link_type", link_type, domain.LINK_TYPES)
    target = _require(target, "target")
    if find_link(session, project_id, link_type, target) is not None:
        raise ValidationError("this link already exists for the project")
    return base.add(session, ExternalLink(project_id=project_id, link_type=link_type,
                                          target=target, description=description, **provenance))


def list_links(session: Session, project_id: int | None = None,
               include_archived: bool = False) -> list[ExternalLink]:
    return _list(session, ExternalLink, project_id, include_archived, (ExternalLink.id,))


# ---- Outputs --------------------------------------------------------------------------------

OUTPUT_FIELDS = ("tool_id", "output_type", "location", "verification_status", "verification_note")


def create_output(session: Session, project_id: int, title: str, **fields: Any) -> AIOutput:
    _unknown(fields, OUTPUT_FIELDS)
    _choice("output_type", fields.get("output_type"), domain.OUTPUT_TYPES)
    _choice("verification_status", fields.get("verification_status"), domain.VERIFICATION_STATUSES)
    return _create(session, AIOutput, "OUT", project_id, title=_require(title, "title"), **fields)


def update_output(session: Session, output_id: int, **changes: Any) -> AIOutput:
    record = base.get(session, AIOutput, output_id)
    if record is None:
        raise NotFoundError(f"output {output_id} not found")
    _unknown(changes, OUTPUT_FIELDS)
    _choice("output_type", changes.get("output_type"), domain.OUTPUT_TYPES)
    _choice("verification_status", changes.get("verification_status"),
            domain.VERIFICATION_STATUSES)
    for field, value in changes.items():
        setattr(record, field, value)
    session.flush()
    return record


def list_outputs(session: Session, project_id: int | None = None,
                 include_archived: bool = False) -> list[AIOutput]:
    return _list(session, AIOutput, project_id, include_archived, (AIOutput.business_id,))


def search_lessons(session: Session, query: str, include_archived: bool = False) -> list[LessonLearned]:
    """Case-insensitive search across lessons of all projects (PAI-019)."""
    needle = query.strip().lower()
    rows = _list(session, LessonLearned, None, include_archived, (LessonLearned.id.desc(),))
    if not needle:
        return rows
    return [r for r in rows if needle in (r.lesson or "").lower()
            or needle in (r.category or "").lower()]
