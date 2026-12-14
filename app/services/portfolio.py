"""Personal portfolio board data (SRS 7.6, PAI-021). AI spend arrives in v0.2."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from app.calculations import dashboard as calc
from app.database.models import Project
from app.services import health as health_service
from app.services import milestones as milestone_service
from app.services import projects as project_service
from app.services import registers as reg
from app.services import spend as spend_service


@dataclass
class PortfolioRow:
    project: Project
    last_activity: date | None
    stale: bool
    open_actions: int
    overdue_actions: int
    tools: list[str] = field(default_factory=list)
    month_spend: float | None = None  # month-to-date AI spend; None = unknown
    actions_done_pct: float | None = None  # None = no actions
    milestones_achieved: int = 0
    milestones_total: int = 0
    next_milestone: str | None = None  # open milestone with the earliest target date
    next_milestone_date: date | None = None


def portfolio_rows(
    session: Session, today: date, stale_days: int, *, status: str | None = None,
    category: str | None = None, tool: str | None = None,
    data_classification: str | None = None,
) -> list[PortfolioRow]:
    projects = project_service.list_projects(
        session, track="Personal", status=status, category=category,
        data_classification=data_classification)
    rows: list[PortfolioRow] = []
    for p in projects:
        h = health_service.project_health(session, p, today, stale_days)
        used = {link.tool.name for link in reg.list_project_tools(session, p.id)}
        used |= set(h.sessions_per_tool)
        ranked = sorted(used, key=lambda n: (-h.sessions_per_tool.get(n, 0), n))
        if tool and tool not in used:
            continue
        month_spend = spend_service.project_month_spend(
            session, p.id, spend_service.month_key(today)).total
        actions = reg.list_actions(session, p.id)
        done = sum(a.board_status == "Done" for a in actions)
        milestones = milestone_service.list_milestones(session, p.id)
        upcoming = min((m for m in milestones
                        if m.status in ("Planned", "In progress") and m.target_date),
                       key=lambda m: m.target_date, default=None)
        rows.append(PortfolioRow(
            p, h.last_activity, h.stale, h.open_actions, h.overdue_actions, ranked, month_spend,
            calc.percent(done, len(actions)),
            sum(m.status == "Achieved" for m in milestones), len(milestones),
            upcoming.name if upcoming else None, upcoming.target_date if upcoming else None))
    return rows
