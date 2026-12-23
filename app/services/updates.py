"""Apply `/pm-update` session files from the data folder's inbox.

One JSON file updates one project. A file is applied completely or not at all, then moved to
`inbox/processed/` or `inbox/rejected/` (with the reason). Records are matched by title, name
or text, so importing the same content twice adds nothing.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import Settings
from app.database.connection import utcnow
from app.services import milestones as milestone_service
from app.services import projects as project_service
from app.services import registers as reg
from app.services.errors import NotFoundError, ValidationError
from app.utils.secrets import find_secret_like

SCHEMA = "pm-update/1"
MAX_BYTES = 1_000_000
KEYS = {"schema", "project_id", "date", "next_action", "actions", "decisions", "lessons",
        "milestones"}
ACTION_KEYS = {"title", "status", "due_date", "priority"}
MILESTONE_KEYS = {"name", "status", "target_date"}


@dataclass(frozen=True)
class Result:
    file: str
    ok: bool
    message: str


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{label} must be a non-empty text")
    return value.strip()


def _items(data: dict, key: str) -> list:
    value = data.get(key) or []
    if not isinstance(value, list):
        raise ValidationError(f"{key} must be a list")
    return value


def _date(value: Any, label: str) -> date:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{label} must be a date like 2026-12-31") from None


def _entry(item: Any, key: str, allowed: set[str], name_key: str) -> dict:
    """A record from a list, with the empty fields left out (empty means: do not change)."""
    if not isinstance(item, dict) or set(item) - allowed:
        raise ValidationError(f"{key}: unknown or malformed entry")
    entry = {k: v for k, v in item.items() if v is not None}
    entry[name_key] = _text(entry.get(name_key), f"{key} {name_key}")
    for field in ("due_date", "target_date"):
        if field in entry:
            entry[field] = _date(entry[field], field)
    return entry


def _apply_actions(session: Session, project_id: int, items: list, day: date) -> int:
    for item in items:
        entry = _entry(item, "actions", ACTION_KEYS, "title")
        title = entry.pop("title")
        if "status" in entry:
            entry["board_status"] = entry.pop("status")
        same = [a for a in reg.list_actions(session, project_id)
                if a.title.casefold() == title.casefold()]
        if same:
            target = next((a for a in same if a.board_status != "Done"), same[0])
            changes = {k: v for k, v in entry.items() if getattr(target, k) != v}
            if changes:
                reg.update_action(session, target.id, completed_on=day, **changes)
        else:
            reg.create_action(session, project_id, title, completed_on=day, **entry)
    return len(items)


def _apply_milestones(session: Session, project_id: int, items: list) -> int:
    for item in items:
        entry = _entry(item, "milestones", MILESTONE_KEYS, "name")
        name = entry.pop("name")
        found = milestone_service.find_by_name(session, project_id, name)
        if found:
            changes = {k: v for k, v in entry.items() if getattr(found, k) != v}
            if changes:
                milestone_service.update_milestone(session, found.id, **changes)
        else:
            milestone_service.create_milestone(session, project_id, name, **entry)
    return len(items)


def apply_update(session: Session, data: Any) -> str:
    """Apply one parsed file and return a one-line summary."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValidationError(f'schema must be "{SCHEMA}"')
    if unknown := set(data) - KEYS:
        raise ValidationError(f"unknown keys: {', '.join(sorted(unknown))}")
    business_id = _text(data.get("project_id"), "project_id")
    project = project_service.find_by_business_id(session, business_id)
    if project is None or project.archived_at is not None:
        raise ValidationError(f"no active project {business_id}; check the ID on the Projects page")
    day = _date(data["date"], "date") if data.get("date") else date.today()
    counts = [f"{_apply_actions(session, project.id, _items(data, 'actions'), day)} actions",
              f"{_apply_milestones(session, project.id, _items(data, 'milestones'))} milestones"]

    seen = {d.decision.casefold() for d in reg.list_decisions(session, project.id)}
    added = 0
    for item in _items(data, "decisions"):
        text = _text(item, "decisions")
        if text.casefold() not in seen:
            reg.create_decision(session, project.id, text, decided_on=day)
            seen.add(text.casefold())
            added += 1
    counts.append(f"{added} new decisions")

    seen = {x.lesson.casefold() for x in reg.list_lessons(session, project.id)}
    added = 0
    for item in _items(data, "lessons"):
        text = _text(item, "lessons")
        if text.casefold() not in seen:
            reg.create_lesson(session, project.id, text, recorded_on=day)
            seen.add(text.casefold())
            added += 1
    counts.append(f"{added} new lessons")

    if data.get("next_action"):
        project_service.update_project(session, project.id,
                                       next_action=_text(data["next_action"], "next_action"))
    project.manual_activity_at = utcnow()
    return f"{business_id}: {', '.join(counts)}"


def _read(path: Path) -> Any:
    if path.stat().st_size > MAX_BYTES:
        raise ValidationError("the file is larger than 1 MB")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValidationError("the file is not valid JSON") from None
    if found := find_secret_like(data):
        raise ValidationError(f"looks like it holds a secret ({', '.join(found)}); "
                              "remove it from the file")
    return data


def _move(path: Path, folder: str) -> Path:
    target_dir = path.parent / folder
    target_dir.mkdir(exist_ok=True)
    target, n = target_dir / path.name, 1
    while target.exists():
        n += 1
        target = target_dir / f"{path.stem}_{n}{path.suffix}"
    return path.rename(target)


def pending_files(settings: Settings) -> list[Path]:
    return sorted(settings.inbox_dir.glob("*.json"))


def rejected_files(settings: Settings) -> list[str]:
    return sorted(p.name for p in (settings.inbox_dir / "rejected").glob("*.json"))


def import_inbox(settings: Settings,
                 open_session: Callable[[], AbstractContextManager[Session]]) -> list[Result]:
    """Import every waiting file, oldest name first. `open_session` commits on success."""
    results = []
    for path in pending_files(settings):
        try:
            data = _read(path)
            with open_session() as session:
                message = apply_update(session, data)
        except (ValidationError, NotFoundError) as exc:
            moved = _move(path, "rejected")
            moved.with_name(moved.name + ".error.txt").write_text(str(exc), encoding="utf-8")
            results.append(Result(path.name, False, str(exc)))
        except (SQLAlchemyError, OSError) as exc:  # left in the inbox for the next try
            results.append(Result(path.name, False, f"not imported: {type(exc).__name__}"))
        else:
            _move(path, "processed")
            results.append(Result(path.name, True, message))
    return results
