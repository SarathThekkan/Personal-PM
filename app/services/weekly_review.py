"""Weekly personal review (SRS 12.5). Read-only; nothing here changes data."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import pandas as pd
from sqlalchemy.orm import Session

from app.calculations import health as health_calc
from app.services import health as health_service
from app.services import projects as project_service
from app.services import registers as reg
from app.services import spend as spend_service
from app.services.export import to_xlsx_bytes


def default_period(today: date) -> tuple[date, date]:
    """The seven days ending today."""
    return today - timedelta(days=6), today


def _in_period(value: date | datetime | None, start: date, end: date) -> bool:
    if value is None:
        return False
    day = value.date() if isinstance(value, datetime) else value
    return start <= day <= end


@dataclass
class WeeklyReview:
    start: date
    end: date
    projects: list[dict] = field(default_factory=list)
    stale: list[dict] = field(default_factory=list)
    sessions: list[dict] = field(default_factory=list)
    sessions_by_project_tool: list[dict] = field(default_factory=list)
    time_spent: list[dict] = field(default_factory=list)
    outputs: list[dict] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)
    lessons: list[dict] = field(default_factory=list)
    spend_month: str = ""
    spend: list[dict] = field(default_factory=list)
    focus_suggestions: list[str] = field(default_factory=list)


def build_review(session: Session, start: date, end: date, stale_days: int) -> WeeklyReview:
    r = WeeklyReview(start, end)
    personal = project_service.list_projects(session, track="Personal")
    counts: dict[tuple[str, str], int] = {}
    for p in personal:
        h = health_service.project_health(session, p, end, stale_days)
        if p.status == "Active":
            r.projects.append({"Project": f"{p.business_id} · {p.name}", "Status": p.status,
                               "Next action": p.next_action,
                               "Last activity": h.last_activity})
        if h.stale:
            r.stale.append({"Project": f"{p.business_id} · {p.name}",
                            "Last activity": h.last_activity})
        sessions = [s for s in reg.list_sessions(session, p.id)
                    if _in_period(s.session_date, start, end)]
        for s in sessions:
            r.sessions.append({"Project": p.business_id, "Date": s.session_date,
                               "Tool": s.tool.name, "Summary": s.outcome_summary,
                               "Minutes": s.duration_minutes})
            counts[(p.business_id, s.tool.name)] = counts.get((p.business_id, s.tool.name), 0) + 1
        if sessions:
            total, missing = health_calc.time_spent([s.duration_minutes for s in sessions])
            r.time_spent.append({"Project": p.business_id, "Minutes (known)": total,
                                 "Sessions without duration": missing})
        for o in reg.list_outputs(session, p.id):
            if _in_period(o.created_at, start, end):
                r.outputs.append({"Project": p.business_id, "Output": o.title,
                                  "Verification": o.verification_status})
        for d in reg.list_decisions(session, p.id):
            if _in_period(d.created_at, start, end):
                r.decisions.append({"Project": p.business_id, "Decision": d.decision,
                                    "AI input": d.ai_input})
        for ls in reg.list_lessons(session, p.id):
            if _in_period(ls.created_at, start, end):
                r.lessons.append({"Project": p.business_id, "Lesson": ls.lesson,
                                  "Category": ls.category})
        if p.status == "Active":
            if p.next_action:
                r.focus_suggestions.append(f"{p.business_id}: {p.next_action}")
            for a in reg.list_actions(session, p.id):
                if a.board_status in ("Next", "In progress"):
                    r.focus_suggestions.append(f"{p.business_id} {a.business_id}: {a.title}")
    r.sessions_by_project_tool = [
        {"Project": proj, "Tool": tool, "Sessions": n} for (proj, tool), n in sorted(counts.items())]
    r.spend_month = spend_service.month_key(end)
    pf = spend_service.portfolio_spend(session, r.spend_month)
    r.spend = [{"Project": row.project.business_id, "Usage": row.spend.usage,
                "Subscription share": row.spend.subscription, "Total": row.spend.total}
               for row in pf.rows]
    r.spend.append({"Project": "Unallocated subscriptions", "Usage": None,
                    "Subscription share": pf.unallocated, "Total": pf.unallocated})
    return r


def review_frames(r: WeeklyReview, focus_note: str = "") -> dict[str, pd.DataFrame]:
    """Sheets for the Excel export. Empty cells mean unknown, never zero."""
    head = pd.DataFrame([{"Period start": r.start, "Period end": r.end,
                          "Spend month": r.spend_month,
                          "Planned focus (your note)": focus_note or None}])
    return {
        "Summary": head,
        "Active projects": pd.DataFrame(r.projects),
        "Stale": pd.DataFrame(r.stale),
        "Sessions": pd.DataFrame(r.sessions),
        "By project and tool": pd.DataFrame(r.sessions_by_project_tool),
        "Time spent": pd.DataFrame(r.time_spent),
        "Outputs": pd.DataFrame(r.outputs),
        "Decisions": pd.DataFrame(r.decisions),
        "Lessons": pd.DataFrame(r.lessons),
        "AI spend": pd.DataFrame(r.spend),
        "Focus suggestions": pd.DataFrame({"Suggestion": r.focus_suggestions}),
    }


def review_xlsx(r: WeeklyReview, focus_note: str = "") -> bytes:
    return to_xlsx_bytes(review_frames(r, focus_note))
