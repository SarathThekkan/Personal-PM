"""In-app alerts for personal projects (SRS Section 10). Read-only.

Severity separates actual breaches from forecasts and warnings:
  breach  = the condition is true now (overdue, over budget, backup failed)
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
from app.services import spend as spend_service
from app.services import update_import as update_service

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
    alerts += _spend_alerts(session, today)
    alerts += _inbox_alerts(session, settings)
    alerts += _backup_alerts(settings)
    return sorted(alerts, key=lambda a: (a.severity != BREACH, a.kind, a.project or ""))


def _spend_alerts(session: Session, today: date) -> list[Alert]:
    pf = spend_service.portfolio_spend(session, spend_service.month_key(today))
    out = [Alert("AI spend warning", BREACH,
                 f"{r.project.name} spent {r.spend.total:.2f} of its {r.budget:.2f} monthly budget.",
                 r.project.business_id)
           for r in pf.rows if r.status == "over"]
    if pf.overall_status == "over":
        out.append(Alert("AI spend warning", BREACH,
                         f"Portfolio AI spend {pf.total:.2f} exceeds the {pf.overall_budget:.2f} "
                         "monthly budget."))
    return out


def _inbox_alerts(session: Session, settings: Settings) -> list[Alert]:
    out = []
    pending = update_service.list_review_items(session)
    if pending:
        out.append(Alert("Inbox review", WARNING,
                         f"{len(pending)} AI update item(s) wait for your confirmation."))
    held = update_service.list_held(session)
    if held:
        out.append(Alert("Inbox review", WARNING, f"{len(held)} AI update file(s) are held."))
    rejected = list(settings.rejected_dir.glob("*.error.txt")) if settings.rejected_dir.exists() \
        else []
    if rejected:
        out.append(Alert("Inbox review", WARNING,
                         f"{len(rejected)} AI update file(s) were rejected (see inbox/rejected)."))
    return out


def _backup_alerts(settings: Settings) -> list[Alert]:
    status = backup_module.last_status(settings)
    if status and status.get("ok") is False:
        return [Alert("Backup warning", BREACH,
                      f"The last backup failed: {status.get('message', 'unknown error')}")]
    return []
