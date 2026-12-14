"""Project health use cases: last activity, stale flag, time spent, closure review (SRS 5.9)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from app.calculations import actions as action_calc
from app.calculations import health as calc
from app.database.models import AIOutput, Project
from app.services import registers as reg


@dataclass
class ProjectHealth:
    project_id: int
    last_activity: date | None
    stale: bool
    minutes_spent: int | None
    sessions_without_duration: int
    sessions_per_tool: dict[str, int] = field(default_factory=dict)
    open_actions: int = 0
    overdue_actions: int = 0


def project_health(
    session: Session, project: Project, today: date, stale_days: int
) -> ProjectHealth:
    sessions = reg.list_sessions(session, project.id)
    actions = reg.list_actions(session, project.id)
    outputs = reg.list_outputs(session, project.id)
    decisions = reg.list_decisions(session, project.id)
    moments = [project.manual_activity_at]
    moments += [s.session_date for s in sessions]
    moments += [a.updated_at for a in actions]
    moments += [o.updated_at for o in outputs]
    moments += [d.updated_at for d in decisions]
    last = calc.last_activity(moments)
    minutes, missing = calc.time_spent([s.duration_minutes for s in sessions])
    return ProjectHealth(
        project_id=project.id,
        last_activity=last,
        stale=calc.is_stale(project.status, last, today, stale_days,
                            fallback=project.created_at.date()),
        minutes_spent=minutes,
        sessions_without_duration=missing,
        sessions_per_tool=calc.sessions_per_tool(s.tool.name for s in sessions),
        open_actions=sum(a.board_status != "Done" for a in actions),
        overdue_actions=len(action_calc.overdue_actions(actions, today)),
    )


def unreviewed_outputs(session: Session, project_id: int) -> list[AIOutput]:
    """Outputs still 'Not reviewed', listed for attention at closure (SRS 5.9)."""
    return [o for o in reg.list_outputs(session, project_id)
            if o.verification_status == "Not reviewed"]
