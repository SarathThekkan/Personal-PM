"""Apply a validated pm-ai-update/1 document to the database (SRS 9.5, PAI-024..031).

File handling (reading, moving, error reports) lives in `app.integrations.inbox`.
Rules: idempotent by update_id; projects are never created; null never overwrites a known
value; status changes, action closures and Accepted outputs wait in the review queue.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app import domain
from app.config import AutoApply
from app.database.connection import utcnow
from app.database.models import AIUpdateImport, AIUpdateReviewItem, Project
from app.database.repositories import base
from app.services import milestones as milestone_service
from app.services import projects as project_service
from app.services import registers as reg
from app.services import spend as spend_service
from app.services.errors import NotFoundError, ValidationError
from app.utils.secrets import find_secret_like

APPLIED, HELD, DISCARDED = "Applied", "Held", "Discarded"
PUBLIC_CLASSES = ("Public", "Personal")
REVIEW_KINDS = ("status_change", "action_closure", "output_accepted", "profile_change")
AUTO_KINDS = ("session", "link", "lesson", "action", "decision", "output", "next_action")


@dataclass
class ImportResult:
    update_id: str
    disposition: str  # applied | held | duplicate
    messages: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)
    review_items: int = 0
    import_id: int | None = None


def find_import(session: Session, update_id: str) -> AIUpdateImport | None:
    rows = base.list_where(session, AIUpdateImport, AIUpdateImport.update_id == update_id)
    return rows[0] if rows else None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def hold_reasons(session: Session, data: dict, project: Project | None) -> list[str]:
    """Why a valid file must wait for the owner (PAI-028, PAI-030)."""
    reasons: list[str] = []
    if project is None:
        reasons.append(f"unknown project ID {data['project']['project_id']!r}: "
                       "map it to an existing project")
    labels = find_secret_like(data)
    if labels:
        reasons.append("contains values resembling " + ", ".join(labels))
    if data.get("confidential_data_included") is True and (
        project is None or project.data_classification in PUBLIC_CLASSES
    ):
        cls = project.data_classification if project else "unknown"
        reasons.append(f"declares confidential data but the project is classified {cls}")
    return reasons


def _record_hold(session: Session, data: dict, file_name: str, reasons: list[str],
                 existing: AIUpdateImport | None) -> AIUpdateImport:
    src = data.get("source") or {}
    row = existing or AIUpdateImport(update_id=data["update_id"], file_name=file_name)
    row.status = HELD
    row.project_ref = data["project"]["project_id"]
    row.source_tool, row.source_model = src.get("tool"), src.get("model")
    row.error_report = "; ".join(reasons)
    if existing is None:
        base.add(session, row)
    session.flush()
    return row


@dataclass
class _Ctx:
    session: Session
    project: Project
    update_id: str
    tool: str | None
    model: str | None
    auto: AutoApply
    result: ImportResult
    import_row: AIUpdateImport

    @property
    def provenance(self) -> dict[str, Any]:
        return {"source_update_id": self.update_id, "source_tool": self.tool,
                "source_model": self.model}

    def count(self, key: str, n: int = 1) -> None:
        self.result.counts[key] = self.result.counts.get(key, 0) + n

    def queue(self, kind: str, summary: str, payload: dict) -> None:
        base.add(self.session, AIUpdateReviewItem(
            import_id=self.import_row.id, project_id=self.project.id, kind=kind,
            summary=summary, payload=payload))
        self.result.review_items += 1


def _gate(ctx: _Ctx, kind: str, enabled: bool, summary: str, payload: dict) -> bool:
    """True when the record should be applied now; otherwise it is queued for review."""
    if enabled:
        return True
    ctx.queue(kind, summary, payload)
    return False


# ---- applying one kind of record (also used when a queued item is approved) ---------------

def _apply_session(session: Session, project: Project, p: dict, prov: dict) -> None:
    tool = reg.get_or_create_tool(session, p.get("tool") or "Unknown tool")
    reg.create_session(
        session, project.id, date.fromisoformat(p["date"]), tool.id, p["summary"],
        model=p.get("model"), objective=p.get("objective"),
        duration_minutes=p.get("duration_minutes"),
        duration_basis=p.get("duration_basis") or None, follow_up=p.get("follow_up"),
        conversation_ref=p.get("conversation_ref"), **prov)
    reg.set_project_tool(session, project.id, tool.id)


def _apply_link(session: Session, project: Project, p: dict, prov: dict) -> bool:
    kind = p.get("type") or "other"
    if reg.find_link(session, project.id, kind, p["target"]):
        return False
    reg.create_link(session, project.id, kind, p["target"], p.get("description"), **prov)
    return True


def _apply_lesson(session: Session, project: Project, p: dict, prov: dict) -> bool:
    if any(x.lesson == p["lesson"] for x in reg.list_lessons(session, project.id)):
        return False
    reg.create_lesson(session, project.id, p["lesson"], category=p.get("category"), **prov)
    return True


def _apply_action(session: Session, project: Project, p: dict, prov: dict) -> bool:
    existing = next((a for a in reg.list_actions(session, project.id)
                     if a.title.lower() == p["title"].lower() and a.board_status != "Done"), None)
    due = _parse_date(p.get("due_date"))
    if existing is None:
        reg.create_action(session, project.id, p["title"], priority=p.get("priority"),
                          due_date=due, board_status=p.get("status") or "Backlog", **prov)
        return True
    changes = {field: new for field, new in (("board_status", p.get("status")), ("due_date", due))
               if new and new != getattr(existing, field)}  # null never overwrites
    if not changes:
        return False
    reg.update_action(session, existing.id, changed_by="AI update", **changes)
    return True


def _apply_decision(session: Session, project: Project, p: dict, prov: dict) -> bool:
    if any(d.decision == p["decision"] for d in reg.list_decisions(session, project.id)):
        return False
    ai = p.get("ai_input")
    reg.create_decision(session, project.id, p["decision"], rationale=p.get("rationale"),
                        ai_input=True if ai is None else ai, **prov)
    return True


def _apply_output(session: Session, project: Project, p: dict, prov: dict) -> bool:
    if any(o.title == p["title"] and o.location == p.get("location")
           for o in reg.list_outputs(session, project.id)):
        return False
    reg.create_output(session, project.id, p["title"], output_type=p.get("type") or "other",
                      location=p.get("location"),
                      verification_status=p.get("verification_status") or "Not reviewed",
                      verification_note=p.get("verification_note"), **prov)
    return True


def _apply_next_action(session: Session, project: Project, p: dict, _prov: dict) -> None:
    project_service.update_project(session, project.id, next_action=p["next_action"],
                                   changed_by="AI update")


def _apply_status_change(session: Session, project: Project, p: dict, _prov: dict) -> None:
    project_service.update_project(session, project.id, status=p["status"],
                                   changed_by="AI update (confirmed)")


def _apply_action_closure(session: Session, project: Project, p: dict, prov: dict) -> None:
    match = next((a for a in reg.list_actions(session, project.id)
                  if a.title.lower() == p["title"].lower() and a.board_status != "Done"), None)
    if match is None:
        reg.create_action(session, project.id, p["title"], board_status="Done",
                          closure_evidence=p.get("evidence"), **prov)
    else:
        reg.update_action(session, match.id, board_status="Done",
                          closure_evidence=p.get("evidence"), changed_by="AI update (confirmed)")


def _apply_output_accepted(session: Session, project: Project, p: dict, _prov: dict) -> None:
    for o in reg.list_outputs(session, project.id):
        if o.title == p["title"] and o.location == p.get("location"):
            reg.update_output(session, o.id, verification_status="Accepted")
            return
    raise NotFoundError(f"output {p['title']!r} not found")


def _enable_module(session: Session, project: Project, module: str) -> None:
    """Imported records must be visible, so their module is switched on."""
    if (module in domain.MODULES_BY_TRACK[project.track]
            and not project_service.module_enabled(project, module)):
        project_service.set_modules(
            session, project.id, [*project_service.enabled_modules(project), module])


def _apply_milestone(session: Session, project: Project, p: dict, prov: dict) -> bool:
    _enable_module(session, project, "milestones")
    existing = milestone_service.find_by_name(session, project.id, p["name"])
    status = p.get("status")
    start, target = _parse_date(p.get("start_date")), _parse_date(p.get("target_date"))
    end = target or (existing.target_date if existing else None)
    begin = start or (existing.start_date if existing else None)
    if begin and end and begin > end:
        start = None  # an impossible start date is dropped, the rest still imports
        if existing and existing.start_date and target and existing.start_date > target:
            target = None
    if existing is None:
        milestone_service.create_milestone(
            session, project.id, p["name"], status=status or "Planned",
            start_date=start, target_date=target, **prov)
        return True
    changes = {field: new for field, new in
               (("status", status), ("start_date", start), ("target_date", target))
               if new and new != getattr(existing, field)}  # null never overwrites a known value
    if not changes:
        return False
    milestone_service.update_milestone(session, existing.id, changed_by="AI update", **changes)
    return True


def _apply_spend(session: Session, project: Project, p: dict, prov: dict) -> None:
    tool = reg.find_tool(session, p["tool"]) if p.get("tool") else None
    spend_service.add_usage_cost(
        session, project.id, p["month"], p["amount"], tool_id=tool.id if tool else None,
        currency=p.get("currency"), note="from AI update", **prov)


PROFILE_TEXT = ("goal", "definition_of_done", "category", "priority")
PROFILE_DATES = ("start_date", "target_date")


def _apply_profile(session: Session, project: Project, p: dict, _prov: dict) -> None:
    changes = {k: _parse_date(v) if k in PROFILE_DATES else v for k, v in p.items()}
    project_service.update_project(session, project.id, changed_by="AI update", **changes)


_APPLIERS = {
    "profile": _apply_profile, "profile_change": _apply_profile,
    "milestone": _apply_milestone, "spend": _apply_spend,
    "link": _apply_link, "lesson": _apply_lesson, "action": _apply_action,
    "decision": _apply_decision, "output": _apply_output, "next_action": _apply_next_action,
    "status_change": _apply_status_change, "action_closure": _apply_action_closure,
    "output_accepted": _apply_output_accepted,
}


def _apply_one(kind: str, session: Session, project: Project, payload: dict, prov: dict) -> bool:
    if kind == "session":
        _apply_session(session, project, payload, prov)
        return True
    created = _APPLIERS[kind](session, project, payload, prov)
    return created is not False


# ---- document traversal ---------------------------------------------------------------------

def _follow_up(status: dict) -> str | None:
    lines = []
    if status.get("progress_note"):
        lines.append(f"Progress: {status['progress_note']}")
    if status.get("blockers"):
        lines.append("Blockers: " + "; ".join(status["blockers"]))
    return "\n".join(lines) or None


def _plan_profile(ctx: _Ctx, data: dict) -> None:
    """Empty project fields are filled; replacing a value the owner has waits for approval.
    Priority always has a value, so a different priority is always a change."""
    given = data.get("project_profile") or {}
    fill, change = {}, {}
    for key in (*PROFILE_TEXT, *PROFILE_DATES):
        new = given.get(key)
        current = getattr(ctx.project, key)
        current = current.isoformat() if isinstance(current, date) else current
        if not new or new == current:
            continue
        (change if current else fill)[key] = new
    if fill and _gate(ctx, "profile", ctx.auto.profile,
                      f"Project details: {', '.join(fill)}", fill):
        try:
            with ctx.session.begin_nested():
                _apply_profile(ctx.session, ctx.project, fill, ctx.provenance)
            ctx.count("project_fields", len(fill))
        except ValidationError as exc:
            ctx.result.messages.append(f"project details not applied: {exc}")
    if change:
        text = ", ".join(f"{k} → {str(v)[:40]}" for k, v in change.items())
        ctx.queue("profile_change", f"Change project details: {text}", change)


def _plan_session(ctx: _Ctx, data: dict) -> None:
    s = data.get("session") or {}
    summary = s.get("outcome_summary")
    if not summary:
        return
    when = s.get("date") or (data.get("created_at") or "")[:10] or date.today().isoformat()
    if _parse_date(when) is None:
        ctx.result.messages.append(f"session date {when!r} is not valid; session skipped")
        return
    src = data.get("source") or {}
    payload = {
        "date": when, "summary": summary, "objective": s.get("objective"),
        "duration_minutes": s.get("duration_minutes"), "duration_basis": s.get("duration_basis"),
        "tool": src.get("tool"), "model": src.get("model"),
        "conversation_ref": src.get("conversation_ref"),
        "follow_up": _follow_up(data.get("project_status") or {}),
    }
    if _gate(ctx, "session", ctx.auto.sessions, f"Session {when}: {summary[:80]}", payload):
        _apply_one("session", ctx.session, ctx.project, payload, ctx.provenance)
        ctx.count("sessions")


def _plan_simple(ctx: _Ctx, kind: str, enabled: bool, items: list[dict], label: str,
                 summary_key: str) -> None:
    for item in items:
        if _gate(ctx, kind, enabled, f"{label}: {str(item[summary_key])[:80]}", item):
            if _apply_one(kind, ctx.session, ctx.project, item, ctx.provenance):
                ctx.count(kind + "s")
            else:
                ctx.count("duplicates_skipped")


def _plan_outputs(ctx: _Ctx, items: list[dict]) -> None:
    for item in items:
        accepted = item.get("verification_status") == "Accepted"
        payload = dict(item, verification_status="Reviewed") if accepted else item
        if _gate(ctx, "output", ctx.auto.outputs, f"Output: {item['title'][:80]}", payload):
            if _apply_one("output", ctx.session, ctx.project, payload, ctx.provenance):
                ctx.count("outputs")
            else:
                ctx.count("duplicates_skipped")
        if accepted:
            ctx.queue("output_accepted", f"Mark output Accepted: {item['title'][:80]}",
                      {"title": item["title"], "location": item.get("location")})


def _plan_milestones(ctx: _Ctx, data: dict) -> None:
    for item in data.get("milestones") or []:
        name, status = item.get("name"), item.get("status")
        if not name:
            continue
        if status is not None and status not in domain.MILESTONE_STATUSES:
            ctx.result.messages.append(
                f"milestone {name!r}: unknown status {status!r} ignored")
            status = None
        payload = {"name": name, "status": status, "start_date": item.get("start_date"),
                   "target_date": item.get("target_date")}
        applied = _gate(ctx, "milestone", ctx.auto.milestones,
                        f"Milestone: {name[:80]}", payload)
        if applied and _apply_one("milestone", ctx.session, ctx.project, payload,
                                  ctx.provenance):
            ctx.count("milestones")


def _plan_spend(ctx: _Ctx, data: dict) -> None:
    sp = data.get("spend") or {}
    amount = sp.get("amount")
    if amount is None:
        return
    if sp.get("basis") != "reported":
        ctx.result.messages.append("spend amount ignored: basis is not 'reported'")
        return
    when = (data.get("session") or {}).get("date") or (data.get("created_at") or "")[:10]
    parsed = _parse_date(when)
    month = spend_service.month_key(parsed or date.today())
    payload = {"amount": amount, "currency": sp.get("currency"), "month": month,
               "tool": (data.get("source") or {}).get("tool")}
    if _gate(ctx, "spend", ctx.auto.spend, f"Spend {amount} in {month}", payload):
        _apply_one("spend", ctx.session, ctx.project, payload, ctx.provenance)
        ctx.count("spend_records")


def _plan_status(ctx: _Ctx, data: dict) -> None:
    ps = data.get("project_status") or {}
    na = ps.get("next_action")
    if na and na != ctx.project.next_action:
        payload = {"next_action": na}
        if _gate(ctx, "next_action", ctx.auto.next_action, f"Next action: {na[:80]}", payload):
            _apply_one("next_action", ctx.session, ctx.project, payload, ctx.provenance)
            ctx.count("next_action_updates")
    proposed = ps.get("proposed_status")
    if proposed and proposed != ctx.project.status:
        reason = ps.get("status_reason") or "no reason given"
        ctx.queue("status_change",
                  f"Change status {ctx.project.status} → {proposed} ({reason[:80]})",
                  {"status": proposed, "reason": ps.get("status_reason")})


def _plan_closures(ctx: _Ctx, data: dict) -> None:
    done = {a.title.lower() for a in reg.list_actions(ctx.session, ctx.project.id)
            if a.board_status == "Done"}
    for item in (data.get("actions") or {}).get("completed") or []:
        if item["title"].lower() in done:
            ctx.count("duplicates_skipped")
            continue
        ctx.queue("action_closure", f"Close action: {item['title'][:80]}",
                  {"title": item["title"], "evidence": item.get("evidence")})


def apply_update(
    session: Session, data: dict, file_name: str, auto: AutoApply | None = None, *,
    project_override: int | None = None, allow_held: bool = False,
) -> ImportResult:
    """Apply a schema-valid update. `allow_held` is set when the owner releases a held file."""
    auto = auto or AutoApply()
    update_id = data["update_id"]
    existing = find_import(session, update_id)
    if existing is not None and existing.status in (APPLIED, DISCARDED):
        return ImportResult(update_id, "duplicate",
                            [f"update {update_id} was already processed"], import_id=existing.id)
    ref = data["project"]["project_id"]
    project = (project_service.get_project(session, project_override) if project_override
               else project_service.find_by_business_id(session, ref))
    if not allow_held:
        reasons = hold_reasons(session, data, project)
        if reasons:
            row = _record_hold(session, data, file_name, reasons, existing)
            return ImportResult(update_id, "held", reasons, import_id=row.id)
    if project is None:
        raise ValidationError(f"project {ref!r} not found; map the file to a project first")

    src = data.get("source") or {}
    row = existing or AIUpdateImport(update_id=update_id, file_name=file_name)
    row.status, row.project_ref, row.project_id = APPLIED, ref, project.id
    row.source_tool, row.source_model = src.get("tool"), src.get("model")
    row.processed_at, row.error_report = utcnow(), None
    if existing is None:
        base.add(session, row)
    result = ImportResult(update_id, "applied", import_id=row.id)
    ctx = _Ctx(session, project, update_id, src.get("tool"), src.get("model"), auto, result, row)

    _plan_profile(ctx, data)
    _plan_session(ctx, data)
    for kind, enabled, items, label, key in (
        ("link", auto.links, data.get("links") or [], "Link", "target"),
        ("lesson", auto.lessons, data.get("lessons") or [], "Lesson", "lesson"),
        ("action", auto.actions, (data.get("actions") or {}).get("created") or [], "Action",
         "title"),
        ("decision", auto.decisions, data.get("decisions") or [], "Decision", "decision"),
    ):
        _plan_simple(ctx, kind, enabled, items, label, key)
    _plan_outputs(ctx, data.get("outputs") or [])
    _plan_status(ctx, data)
    _plan_closures(ctx, data)
    _plan_milestones(ctx, data)
    _plan_spend(ctx, data)
    session.flush()
    return result


# ---- review queue ---------------------------------------------------------------------------

def list_review_items(session: Session, status: str | None = "Pending") -> list[AIUpdateReviewItem]:
    conditions = [AIUpdateReviewItem.status == status] if status else []
    return base.list_where(session, AIUpdateReviewItem, *conditions,
                           order_by=(AIUpdateReviewItem.id,))


def _get_item(session: Session, item_id: int) -> AIUpdateReviewItem:
    item = base.get(session, AIUpdateReviewItem, item_id)
    if item is None:
        raise NotFoundError(f"review item {item_id} not found")
    if item.status != "Pending":
        raise ValidationError(f"review item {item_id} was already {item.status.lower()}")
    return item


def approve_review_item(session: Session, item_id: int) -> AIUpdateReviewItem:
    item = _get_item(session, item_id)
    project = project_service.get_project(session, item.project_id)
    imp = base.get(session, AIUpdateImport, item.import_id)
    prov = {"source_update_id": imp.update_id, "source_tool": imp.source_tool,
            "source_model": imp.source_model}
    with session.begin_nested():
        _apply_one(item.kind, session, project, item.payload or {}, prov)
    item.status, item.decided_at = "Approved", utcnow()
    session.flush()
    return item


def pending_count(session: Session, project_id: int | None = None) -> int:
    return sum(1 for i in list_review_items(session)
               if project_id is None or i.project_id == project_id)


def approve_all_review_items(session: Session) -> tuple[int, list[str]]:
    """Approve every pending item. One that fails stays pending and is reported."""
    approved, failures = 0, []
    for item in list_review_items(session):
        try:
            approve_review_item(session, item.id)
            approved += 1
        except (ValidationError, NotFoundError) as exc:
            failures.append(f"{item.summary}: {exc}")
    return approved, failures


def reject_review_item(session: Session, item_id: int) -> AIUpdateReviewItem:
    item = _get_item(session, item_id)
    item.status, item.decided_at = "Rejected", utcnow()
    session.flush()
    return item


def list_held(session: Session) -> list[AIUpdateImport]:
    return base.list_where(session, AIUpdateImport, AIUpdateImport.status == HELD,
                           order_by=(AIUpdateImport.id,))
