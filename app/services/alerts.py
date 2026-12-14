"""In-app alerts for personal projects (SRS Section 10). Read-only.

Severity separates actual breaches from forecasts and warnings:
  breach  = the condition is true now (overdue, stale, backup failed)
  warning = approaching or needs attention (renewal soon, milestone soon, review waiting)
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.calculations import actions as action_calc
from app.config import Settings
from app.integrations import backup as backup_module
from app.services import health as health_service
from app.services import milestones as milestone_service
from app.services import projects as project_service
from app.services import registers as reg

BREACH, WARNING = "breach", "warning"


@dataclass(frozen=True)
class Alert:
    kind: str
    severity: str
    message: str
    project: str | None = None  # project business ID, when the alert belongs to one


def _days(then: date | datetime, today: date) -> int:
    day = then.date() if isinstance(then, datetime) else then
    return (today - day).days


def compute_alerts(session: Session, today: date, settings: Settings) -> list[Alert]:
    th = settings.alerts
    alerts: list[Alert] = []
    for p in project_service.list_projects(session, track="Personal"):
        h = health_service.project_health(session, p, today, settings.stale_days)
        if h.stale:
            since = f"since {h.last_activity}" if h.last_activity else "no activity recorded"
            alerts.append(Alert("Stale project", BREACH,
                                f"{p.name} is Active with no recent activity ({since}).",
                                p.business_id))
        for a in action_calc.overdue_actions(reg.list_actions(session, p.id), today):
            alerts.append(Alert("Overdue action", BREACH,
                                f"{a.business_id} “{a.title}” was due {a.due_date}.",
                                p.business_id))
        for o in health_service.unreviewed_outputs(session, p.id):
            age = _days(o.created_at, today)
            if age > th.output_review_days:
                alerts.append(Alert("Review reminder", WARNING,
                                    f"Output {o.business_id} “{o.title}” has been Not reviewed "
                                    f"for {age} days.", p.business_id))
        for m in milestone_service.list_milestones(session, p.id):
            if milestone_service.is_overdue(m, today):
                alerts.append(Alert("Overdue milestone", BREACH,
                                    f"Milestone “{m.name}” was due {m.target_date}.",
                                    p.business_id))
            elif (m.target_date and m.status in ("Planned", "In progress")
                  and 0 <= (m.target_date - today).days <= th.milestone_days):
                alerts.append(Alert("Upcoming milestone", WARNING,
                                    f"Milestone “{m.name}” is due {m.target_date}.",
                                    p.business_id))
    for t in reg.list_tools(session):
        if t.renewal_date and 0 <= (t.renewal_date - today).days <= th.renewal_days:
            alerts.append(Alert("Renewal reminder", WARNING,
                                f"{t.name} renews on {t.renewal_date}."))
    alerts += _backup_alerts(settings)
    return sorted(alerts, key=lambda a: (a.severity != BREACH, a.kind, a.project or ""))


def _backup_alerts(settings: Settings) -> list[Alert]:
    status = backup_module.last_status(settings)
    if status and status.get("ok") is False:
        return [Alert("Backup warning", BREACH,
                      f"The last backup failed: {status.get('message', 'unknown error')}")]
    return []
