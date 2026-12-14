"""Register export to CSV and Excel (SRS IMP-004, AT-011). No secret fields exist (AT-021)."""
from __future__ import annotations

import io
from collections.abc import Callable
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.services import milestones as milestone_service
from app.services import notes as note_service
from app.services import projects as project_service
from app.services import registers as reg

REGISTERS = (
    "projects", "actions", "decisions", "lessons", "ai_tools", "ai_sessions", "links", "outputs", "milestones",
)
# What the Settings page offers: only records that still have a page (Q-002).
EXPORT_CHOICES = tuple(r for r in REGISTERS if r not in ("ai_tools", "ai_sessions", "links", "outputs"))
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _day(value: Any) -> Any:
    return value.isoformat() if hasattr(value, "isoformat") else value


def _projects(session: Session, project_ids: list[int] | None, archived: bool) -> pd.DataFrame:
    rows = [p for p in project_service.list_projects(session, include_archived=archived)
            if project_ids is None or p.id in project_ids]
    return pd.DataFrame([{
        "Project ID": p.business_id, "Name": p.name, "Track": p.track, "Status": p.status,
        "Priority": p.priority, "Data classification": p.data_classification,
        "Category": p.category, "Goal": p.goal, "Definition of done": p.definition_of_done,
        "Next action": p.next_action, "Start date": _day(p.start_date),
        "Target date": _day(p.target_date), "Archived": p.archived_at is not None,
    } for p in rows])


def _per_project(session: Session, project_ids: list[int] | None, archived: bool,
                 lister: Callable[..., list], row: Callable[[Any, str], dict]) -> pd.DataFrame:
    out: list[dict] = []
    for p in project_service.list_projects(session, include_archived=True):
        if project_ids is not None and p.id not in project_ids:
            continue
        out += [row(r, p.business_id) for r in lister(session, p.id, include_archived=archived)]
    return pd.DataFrame(out)


def _src(r: Any) -> dict:
    return {"Source update": r.source_update_id, "Source tool": r.source_tool,
            "Source model": r.source_model, "AI-generated": r.ai_generated}


def register_frame(
    session: Session, register: str, *, project_ids: list[int] | None = None,
    include_archived: bool = False, equals: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """One register as a table. `equals` filters on exact column values (e.g. Status)."""
    if register not in REGISTERS:
        raise ValueError(f"unknown register {register!r}")
    a = include_archived
    if register == "projects":
        frame = _projects(session, project_ids, a)
    elif register == "ai_tools":
        frame = pd.DataFrame([{
            "Name": t.name, "Vendor": t.vendor, "Tool type": t.tool_type, "Plan": t.plan_tier,
            "Monthly cost": t.monthly_cost, "Renewal date": _day(t.renewal_date),
            "Data handling notes": t.data_handling_notes,
        } for t in reg.list_tools(session, include_archived=a)])
    else:
        builders = {
            "actions": (reg.list_actions, lambda r, pid: {
                "Project ID": pid, "ID": r.business_id, "Title": r.title,
                "Board status": r.board_status, "Owner": r.owner, "Due date": _day(r.due_date),
                "Priority": r.priority, "Closure evidence": r.closure_evidence, **_src(r)}),
            "decisions": (reg.list_decisions, lambda r, pid: {
                "Project ID": pid, "ID": r.business_id, "Decision": r.decision,
                "Rationale": r.rationale, "AI input": r.ai_input,
                "Decided on": _day(r.decided_on), **_src(r)}),
            "lessons": (reg.list_lessons, lambda r, pid: {
                "Project ID": pid, "ID": r.business_id, "Lesson": r.lesson,
                "Category": r.category, **_src(r)}),
            "ai_sessions": (reg.list_sessions, lambda r, pid: {
                "Project ID": pid, "ID": r.business_id, "Date": _day(r.session_date),
                "Tool": r.tool.name, "Model": r.model, "Objective": r.objective,
                "Summary": r.outcome_summary, "Minutes": r.duration_minutes,
                "Duration basis": r.duration_basis, "Follow-up": r.follow_up,
                "Conversation ref": r.conversation_ref, **_src(r)}),
            "milestones": (milestone_service.list_milestones, lambda r, pid: {
                "Project ID": pid, "ID": r.business_id, "Milestone": r.name, "Status": r.status,
                "Start date": r.start_date,
                "Target date": _day(r.target_date), "Achieved on": _day(r.achieved_on),
                **_src(r)}),
            "links": (reg.list_links, lambda r, pid: {
                "Project ID": pid, "Type": r.link_type, "Target": r.target,
                "Description": r.description, **_src(r)}),
            "outputs": (reg.list_outputs, lambda r, pid: {
                "Project ID": pid, "ID": r.business_id, "Title": r.title, "Type": r.output_type,
                "Location": r.location, "Verification": r.verification_status,
                "Verification note": r.verification_note, **_src(r)}),
        }
        lister, row = builders[register]
        frame = _per_project(session, project_ids, a, lister, row)
    for column, value in (equals or {}).items():
        if column in frame.columns:
            frame = frame[frame[column] == value]
    return frame.reset_index(drop=True)


def _safe_cell(value: Any) -> Any:
    """Neutralise spreadsheet formula injection for text cells."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def sanitize(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.apply(lambda col: col.map(_safe_cell)) if len(frame) else frame


def to_csv_bytes(frame: pd.DataFrame) -> bytes:
    return sanitize(frame).to_csv(index=False).encode("utf-8-sig")


def to_xlsx_bytes(frames: dict[str, pd.DataFrame]) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, frame in frames.items():
            sanitize(frame).to_excel(writer, sheet_name=name[:31], index=False)
        if not frames:
            pd.DataFrame().to_excel(writer, sheet_name="empty", index=False)
    return buffer.getvalue()


def export_all(session: Session, **filters: Any) -> dict[str, pd.DataFrame]:
    return {name: register_frame(session, name, **filters) for name in REGISTERS}


def _notes_frame(session: Session, project_ids: list[int] | None,
                 include_archived: bool) -> pd.DataFrame:
    rows = []
    for p in project_service.list_projects(session, include_archived=include_archived):
        if project_ids is not None and p.id not in project_ids:
            continue
        text = note_service.get_note(session, p.id)
        if text:
            rows.append({"Project ID": p.business_id, "Note": text})
    return pd.DataFrame(rows, columns=["Project ID", "Note"])


def export_selected(
    session: Session, registers: list[str], *, project_ids: list[int] | None = None,
    include_archived: bool = False, include_notes: bool = False,
) -> dict[str, pd.DataFrame]:
    """The chosen registers. Sticky notes are private and only added when asked for."""
    frames = {name: register_frame(session, name, project_ids=project_ids,
                                   include_archived=include_archived) for name in registers}
    if include_notes:
        frames["sticky_notes"] = _notes_frame(session, project_ids, include_archived)
    return frames
