"""Prompt and context library (PAI-010). Content that resembles a secret is refused (PAI-018)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app import domain
from app.database.models import PromptItem, PromptProjectLink
from app.database.repositories import base
from app.services import projects as project_service
from app.services.errors import NotFoundError, ValidationError
from app.utils.secrets import find_secret_like

EDITABLE = ("name", "kind", "body", "tags", "effectiveness_notes")


def _clean_tags(tags: list[str] | None) -> list[str]:
    seen: list[str] = []
    for t in tags or []:
        t = t.strip().lower()
        if t and t not in seen:
            seen.append(t)
    return seen


def _check(values: dict) -> None:
    if "name" in values and not (values["name"] or "").strip():
        raise ValidationError("name is required")
    if "body" in values and not (values["body"] or "").strip():
        raise ValidationError("content is required")
    if "kind" in values and values["kind"] not in domain.PROMPT_KINDS:
        raise ValidationError(f"kind must be one of {', '.join(domain.PROMPT_KINDS)}")
    found = find_secret_like([values.get("body"), values.get("effectiveness_notes"),
                              values.get("name")])
    if found:
        raise ValidationError("content looks like a secret (" + ", ".join(found)
                              + "); remove keys, tokens and passwords before saving")


def _next_id(session: Session) -> str:
    return f"PRM-{base.max_sequence(session, PromptItem, 'PRM') + 1:03d}"


def create_prompt(session: Session, name: str, body: str, *, kind: str = "prompt",
                  version: str = "1", tags: list[str] | None = None,
                  effectiveness_notes: str | None = None) -> PromptItem:
    values = {"name": name, "body": body, "kind": kind,
              "effectiveness_notes": effectiveness_notes}
    _check(values)
    name, version = name.strip(), (version or "1").strip()
    if find_version(session, name, version):
        raise ValidationError(f"{name!r} version {version} already exists; use a new version")
    return base.add(session, PromptItem(
        business_id=_next_id(session), name=name, kind=kind, version=version, body=body,
        tags=_clean_tags(tags), effectiveness_notes=effectiveness_notes or None))


def find_version(session: Session, name: str, version: str) -> PromptItem | None:
    rows = base.list_where(session, PromptItem, PromptItem.name == name,
                           PromptItem.version == version)
    return rows[0] if rows else None


def get_prompt(session: Session, prompt_id: int) -> PromptItem:
    item = base.get(session, PromptItem, prompt_id)
    if item is None:
        raise NotFoundError(f"prompt {prompt_id} not found")
    return item


def update_prompt(session: Session, prompt_id: int, **changes) -> PromptItem:
    item = get_prompt(session, prompt_id)
    bad = set(changes) - set(EDITABLE)
    if bad:
        raise ValidationError(f"unknown fields: {sorted(bad)}")
    _check(changes)
    if "tags" in changes:
        changes["tags"] = _clean_tags(changes["tags"])
    for field, value in changes.items():
        setattr(item, field, value)
    session.flush()
    return item


def new_version(session: Session, prompt_id: int, version: str, body: str,
                effectiveness_notes: str | None = None) -> PromptItem:
    """Save a new version of an existing entry; earlier versions stay unchanged."""
    old = get_prompt(session, prompt_id)
    fresh = create_prompt(session, old.name, body, kind=old.kind, version=version,
                          tags=list(old.tags), effectiveness_notes=effectiveness_notes)
    for link in linked_projects(session, old.id):
        link_project(session, fresh.id, link.project_id)
    return fresh


def archive_prompt(session: Session, prompt_id: int) -> PromptItem:
    from app.database.connection import utcnow
    item = get_prompt(session, prompt_id)
    item.archived_at = item.archived_at or utcnow()
    session.flush()
    return item


def link_project(session: Session, prompt_id: int, project_id: int) -> PromptProjectLink:
    get_prompt(session, prompt_id)
    project_service.get_project(session, project_id)
    rows = base.list_where(session, PromptProjectLink,
                           PromptProjectLink.prompt_id == prompt_id,
                           PromptProjectLink.project_id == project_id)
    if rows:
        rows[0].archived_at = None
        session.flush()
        return rows[0]
    return base.add(session, PromptProjectLink(prompt_id=prompt_id, project_id=project_id))


def unlink_project(session: Session, prompt_id: int, project_id: int) -> None:
    from app.database.connection import utcnow
    for row in base.list_where(session, PromptProjectLink,
                               PromptProjectLink.prompt_id == prompt_id,
                               PromptProjectLink.project_id == project_id):
        row.archived_at = row.archived_at or utcnow()
    session.flush()


def linked_projects(session: Session, prompt_id: int) -> list[PromptProjectLink]:
    return base.list_where(session, PromptProjectLink, PromptProjectLink.prompt_id == prompt_id,
                           PromptProjectLink.archived_at.is_(None))


def search(session: Session, query: str = "", *, kind: str | None = None,
           tag: str | None = None, project_id: int | None = None,
           latest_only: bool = False, include_archived: bool = False) -> list[PromptItem]:
    """Case-insensitive search over name, content, tags and effectiveness notes."""
    conditions = [] if include_archived else [PromptItem.archived_at.is_(None)]
    if kind:
        conditions.append(PromptItem.kind == kind)
    items = base.list_where(session, PromptItem, *conditions,
                            order_by=(PromptItem.name, PromptItem.id))
    needle = query.strip().lower()
    if needle:
        items = [i for i in items if needle in " ".join(
            [i.name, i.body, " ".join(i.tags), i.effectiveness_notes or ""]).lower()]
    if tag:
        items = [i for i in items if tag.strip().lower() in i.tags]
    if project_id is not None:
        linked = {link.prompt_id for link in base.list_where(
            session, PromptProjectLink, PromptProjectLink.project_id == project_id,
            PromptProjectLink.archived_at.is_(None))}
        items = [i for i in items if i.id in linked]
    if latest_only:
        newest: dict[str, PromptItem] = {}
        for i in items:
            newest[i.name] = i  # ordered by id within a name: the last one is the newest
        items = list(newest.values())
    return items
