"""Inbox folder handling for AI update files (PAI-024, PAI-027).

Valid files are applied (via `app.services.update_import`) and moved to `processed/`;
invalid ones go to `rejected/` with an error report; files that need the owner (unknown
project, secret-like values) stay in the inbox until released or discarded.
"""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import Settings
from app.database.connection import utcnow
from app.database.repositories import base
from app.integrations.update_schema import validation_errors
from app.services import update_import as svc
from app.services.errors import NotFoundError, ValidationError

MAX_BYTES = 1_000_000


@dataclass
class FileOutcome:
    file_name: str
    disposition: str  # applied | held | duplicate | rejected | still_held
    messages: list[str] = field(default_factory=list)
    result: svc.ImportResult | None = None


def _unique(target: Path) -> Path:
    if not target.exists():
        return target
    stamp = utcnow().strftime("%Y%m%dT%H%M%S%f")
    return target.with_name(f"{target.stem}.{stamp}{target.suffix}")


def _move(path: Path, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    dest = _unique(folder / path.name)
    shutil.move(str(path), str(dest))
    return dest


def _reject(path: Path, settings: Settings, problems: list[str]) -> FileOutcome:
    report = _unique(settings.rejected_dir / f"{path.name}.error.txt")
    settings.rejected_dir.mkdir(parents=True, exist_ok=True)
    report.write_text(
        f"Personal PM could not import {path.name}\nTime: {utcnow().isoformat(timespec='seconds')} UTC\n\n"
        + "\n".join(f"- {p}" for p in problems) + "\n", encoding="utf-8")
    _move(path, settings.rejected_dir)
    return FileOutcome(path.name, "rejected", problems)


def _load(path: Path) -> tuple[dict | None, list[str]]:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None, [f"file is larger than {MAX_BYTES} bytes"]
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError:
        return None, ["file is not valid UTF-8"]
    except json.JSONDecodeError as exc:
        return None, [f"malformed JSON: {exc}"]
    except OSError as exc:
        return None, [f"cannot read file: {exc}"]
    problems = validation_errors(data)
    return (None, problems) if problems else (data, [])


def process_file(session: Session, path: Path, settings: Settings) -> FileOutcome:
    data, problems = _load(path)
    if data is None:
        return _reject(path, settings, problems)
    existing = svc.find_import(session, data["update_id"])
    if existing is not None and existing.status == svc.HELD:
        return FileOutcome(path.name, "still_held", [existing.error_report or "held"])
    try:
        with session.begin_nested():
            result = svc.apply_update(session, data, path.name, settings.auto_apply)
    except (ValidationError, NotFoundError, ValueError) as exc:
        return _reject(path, settings, [f"could not apply update: {exc}"])
    if result.disposition == "held":
        return FileOutcome(path.name, "held", result.messages, result)
    _move(path, settings.processed_dir)
    return FileOutcome(path.name, result.disposition, result.messages, result)


def scan_inbox(session: Session, settings: Settings) -> list[FileOutcome]:
    """Process every `*.json` in the inbox (on start-up and on demand)."""
    outcomes: list[FileOutcome] = []
    for path in sorted(settings.inbox_dir.glob("*.json")):
        outcome = process_file(session, path, settings)
        session.commit()
        outcomes.append(outcome)
    return outcomes


def release_held(
    session: Session, settings: Settings, import_id: int, *,
    project_id: int | None = None, allow_secrets: bool = False,
) -> FileOutcome:
    """Owner releases a held file: optionally map it to a project and accept secret-like text."""
    row = base.get(session, svc.AIUpdateImport, import_id)
    if row is None or row.status != svc.HELD:
        raise NotFoundError(f"held import {import_id} not found")
    path = settings.inbox_dir / row.file_name
    data, problems = _load(path)
    if data is None:
        raise ValidationError("held file cannot be read: " + "; ".join(problems))
    from app.services import projects as project_service
    project = (project_service.get_project(session, project_id) if project_id
               else project_service.find_by_business_id(session, data["project"]["project_id"]))
    if project is None:
        raise ValidationError("choose an existing project to map this update to")
    reasons = [r for r in svc.hold_reasons(session, data, project)
               if "unknown project" not in r]
    if reasons and not allow_secrets:
        raise ValidationError("confirm release of flagged content: " + "; ".join(reasons))
    with session.begin_nested():
        result = svc.apply_update(session, data, row.file_name, settings.auto_apply,
                                  project_override=project.id, allow_held=True)
    _move(path, settings.processed_dir)
    return FileOutcome(row.file_name, "applied", result.messages, result)


def discard_held(session: Session, settings: Settings, import_id: int) -> FileOutcome:
    row = base.get(session, svc.AIUpdateImport, import_id)
    if row is None or row.status != svc.HELD:
        raise NotFoundError(f"held import {import_id} not found")
    row.status, row.processed_at = svc.DISCARDED, utcnow()
    session.flush()
    path = settings.inbox_dir / row.file_name
    if path.exists():
        return _reject(path, settings, ["discarded by the owner"])
    return FileOutcome(row.file_name, "rejected", ["discarded by the owner"])
