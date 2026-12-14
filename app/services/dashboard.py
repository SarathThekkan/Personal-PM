"""Aggregates for the Portfolio and Project cockpit pages (UI spec 7). Read-only. Unknown stays
unknown: no data gives None or an empty list, never a made-up zero. Archived records and
archived projects are excluded."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app import domain
from app.calculations import actions as action_calc
from app.calculations import dashboard as calc
from app.calculations import health as health_calc
from app.database.models import Action
from app.services import health as health_service
from app.services import milestones as milestone_service
from app.services import projects as project_service
from app.services import registers as reg
from app.services import spend as spend_service


def scope_ids(session: Session, project_id: int | None) -> list[int]:
    """One project, or every active-record (non-archived) Personal project."""
    if project_id is not None:
        project_service.get_project(session, project_id)
        return [project_id]
    return [p.id for p in project_service.list_projects(session, track="Personal")]


def _actions(session: Session, ids: list[int]) -> list[Action]:
    return [a for pid in ids for a in reg.list_actions(session, pid)]


@dataclass
class WeeklySeries:
    periods: list[str]
    series: dict[str, list[int]] = field(default_factory=dict)


def sessions_per_week(session: Session, today: date, weeks: int = 8,
                      project_id: int | None = None) -> WeeklySeries:
    """AI sessions per week, one series per tool, busiest tool first."""
    starts = calc.last_weeks(today, weeks)
    by_tool: dict[str, list[date]] = {}
    for pid in scope_ids(session, project_id):
        for s in reg.list_sessions(session, pid):
            by_tool.setdefault(s.tool.name, []).append(s.session_date)
    series = {name: calc.count_by_week(days, starts) for name, days in by_tool.items()}
    series = {n: v for n, v in series.items() if sum(v) > 0}
    ordered = dict(sorted(series.items(), key=lambda kv: (-sum(kv[1]), kv[0])))
    return WeeklySeries([d.strftime("%d %b") for d in starts], ordered)


def project_status_counts(session: Session) -> dict[str, int]:
    counts = dict.fromkeys(domain.PROJECT_STATUSES, 0)
    for p in project_service.list_projects(session, track="Personal"):
        counts[p.status] += 1
    return {k: v for k, v in counts.items() if v}


def action_flow(session: Session, project_id: int | None = None) -> dict[str, int]:
    counts = dict.fromkeys(domain.BOARD_STATUSES, 0)
    for a in _actions(session, scope_ids(session, project_id)):
        counts[a.board_status] += 1
    return counts


def done_per_day(session: Session, today: date, days: int = 14,
                 project_id: int | None = None) -> tuple[list[date], list[int]]:
    buckets = calc.last_days(today, days)
    done = [a.completed_at for a in _actions(session, scope_ids(session, project_id))
            if a.completed_at is not None]
    return buckets, calc.count_by_day(done, buckets)


def burnup(session: Session, today: date, weeks: int = 8,
           project_id: int | None = None) -> tuple[list[str], list[int], list[int]]:
    """Periods (week ends), cumulative done and total scope at each week end."""
    starts = calc.last_weeks(today, weeks)
    ends = [min(s + timedelta(days=6), today) for s in starts]
    actions = _actions(session, scope_ids(session, project_id))
    done = calc.cumulative_until(
        [a.completed_at for a in actions if a.completed_at is not None], ends)
    scope = calc.cumulative_until([a.created_at for a in actions], ends)
    return [s.strftime("%d %b") for s in starts], done, scope


@dataclass
class SpendMonths:
    months: list[str]
    values: list[float | None]
    budget: float | None


def spend_by_month(session: Session, today: date, months: int = 6,
                   project_id: int | None = None) -> SpendMonths:
    keys = calc.last_months(today, months)
    if project_id is not None:
        values = [spend_service.project_month_spend(session, project_id, k).total for k in keys]
        b = spend_service.get_budget(session, project_id)
    else:
        values = [spend_service.portfolio_spend(session, k).total for k in keys]
        b = spend_service.get_budget(session, None)
    return SpendMonths(keys, values, b.monthly_amount if b else None)


@dataclass
class DueLists:
    overdue: list[Action]
    due_soon: list[Action]
    project_names: dict[int, str]  # project id -> name, for display


def due_soon_and_overdue(session: Session, today: date, days: int = 7,
                         project_id: int | None = None) -> DueLists:
    open_actions = [a for a in _actions(session, scope_ids(session, project_id))
                    if a.board_status != "Done" and a.due_date is not None]
    overdue = sorted((a for a in open_actions if action_calc.is_overdue(a.due_date, a.board_status, today)),
                     key=lambda a: a.due_date)
    soon = sorted((a for a in open_actions
                   if today <= a.due_date <= today + timedelta(days=days)),
                  key=lambda a: a.due_date)
    names = {pid: project_service.get_project(session, pid).name
             for pid in {a.project_id for a in (*overdue, *soon)}}
    return DueLists(overdue, soon, names)


def outputs_by_verification(session: Session, project_id: int | None = None) -> dict[str, int]:
    counts = dict.fromkeys(domain.VERIFICATION_STATUSES, 0)
    for pid in scope_ids(session, project_id):
        for o in reg.list_outputs(session, pid):
            counts[o.verification_status] += 1
    return counts


def time_logged(session: Session, project_id: int | None = None,
                since: date | None = None) -> tuple[int | None, int]:
    """(known minutes, sessions without a duration). Minutes are None when none are known."""
    durations = []
    for pid in scope_ids(session, project_id):
        for s in reg.list_sessions(session, pid):
            if since is None or s.session_date >= since:
                durations.append(s.duration_minutes)
    return health_calc.time_spent(durations)


@dataclass
class PortfolioKpis:
    active: int
    on_track_pct: float | None
    stale: int
    overdue_actions: int
    outputs_to_review: int
    month_spend: float | None
    month_budget: float | None


def portfolio_kpis(session: Session, today: date, stale_days: int) -> PortfolioKpis:
    projects = project_service.list_projects(session, track="Personal")
    active = [p for p in projects if p.status == "Active"]
    stale = overdue = on_track = 0
    for p in active:
        h = health_service.project_health(session, p, today, stale_days)
        stale += h.stale
        overdue += h.overdue_actions
        on_track += (not h.stale) and h.overdue_actions == 0
    # overdue actions count across every non-archived Personal project, not only Active ones
    overdue_all = sum(health_service.project_health(session, p, today, stale_days).overdue_actions
                      for p in projects)
    to_review = sum(len(health_service.unreviewed_outputs(session, p.id)) for p in projects)
    month = spend_service.portfolio_spend(session, spend_service.month_key(today))
    return PortfolioKpis(len(active), calc.percent(on_track, len(active)), stale, overdue_all,
                         to_review, month.total, month.overall_budget)


@dataclass
class CockpitKpis:
    actions_done_pct: float | None
    actions_done: int
    actions_total: int
    milestones_achieved: int
    milestones_total: int
    last_activity: date | None
    stale: bool
    minutes_logged: int | None
    sessions_without_duration: int
    outputs_to_review: int
    month_spend: float | None
    month_budget: float | None


def cockpit_kpis(session: Session, project_id: int, today: date, stale_days: int) -> CockpitKpis:
    project = project_service.get_project(session, project_id)
    actions = reg.list_actions(session, project_id)
    done = sum(1 for a in actions if a.board_status == "Done")
    milestones = milestone_service.list_milestones(session, project_id)
    health = health_service.project_health(session, project, today, stale_days)
    key = spend_service.month_key(today)
    b = spend_service.get_budget(session, project_id)
    return CockpitKpis(
        calc.percent(done, len(actions)), done, len(actions),
        sum(1 for m in milestones if m.status == "Achieved"), len(milestones),
        health.last_activity, health.stale, health.minutes_spent, health.sessions_without_duration,
        len(health_service.unreviewed_outputs(session, project_id)),
        spend_service.project_month_spend(session, project_id, key).total,
        b.monthly_amount if b else None)



@dataclass
class CockpitTimeline:
    rows: list[dict]  # name, start, end, status (for charts.timeline)
    undated: list[tuple[str, str]]  # (name, status) of milestones without a target date
    achieved: int
    total: int

    @property
    def completion_pct(self) -> float | None:
        return round(100 * self.achieved / self.total) if self.total else None


def milestone_timeline(session: Session, project_id: int) -> CockpitTimeline:
    """Milestones with a target date: a bar from the start date, else one day wide.
    Those without a target date are listed, not guessed."""
    rows, undated = [], []
    milestones = milestone_service.list_milestones(session, project_id)
    for m in milestones:
        if m.target_date is None:
            undated.append((m.name, m.status))
            continue
        rows.append({"name": m.name, "start": m.start_date or m.target_date,
                     "end": m.target_date + timedelta(days=1),
                     "critical": m.status == "Missed",
                     "milestone": m.start_date is None})
    rows.sort(key=lambda r: r["start"])
    achieved = sum(1 for m in milestones if m.status == "Achieved")
    return CockpitTimeline(rows, undated, achieved, len(milestones))


def recent_sessions(session: Session, project_id: int, limit: int = 5):
    rows = sorted(reg.list_sessions(session, project_id),
                  key=lambda s: (s.session_date, s.id), reverse=True)
    return rows[:limit]


def recent_decisions(session: Session, project_id: int, limit: int = 5):
    rows = sorted(reg.list_decisions(session, project_id), key=lambda d: d.id, reverse=True)
    return rows[:limit]


def spend_by_tool(session: Session, month: str) -> dict[str, float]:
    """Usage costs plus subscription cost per tool for a month; unknown costs are left out."""
    totals: dict[str, float] = {}
    for u in spend_service.list_usage_costs(session, month=month):
        name = "No tool"
        if u.tool_id is not None:
            tool = next((t for t in reg.list_tools(session, include_archived=True)
                         if t.id == u.tool_id), None)
            name = tool.name if tool else name
        totals[name] = totals.get(name, 0.0) + u.amount
    for t in reg.list_tools(session):
        if t.monthly_cost is not None:
            totals[t.name] = totals.get(t.name, 0.0) + t.monthly_cost
    return {k: round(v, 2) for k, v in sorted(totals.items(), key=lambda kv: -kv[1]) if v > 0}


def sessions_by_day_and_tool(rows: list[dict], start: date, end: date) -> tuple[list[str], dict[str, list[int]]]:
    """Review session rows (keys Date, Tool) bucketed per day between start and end."""
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    by_tool: dict[str, list[date]] = {}
    for r in rows:
        by_tool.setdefault(r["Tool"], []).append(r["Date"])
    series = {t: calc.count_by_day(ds, days) for t, ds in sorted(by_tool.items())}
    return [d.strftime("%d %b") for d in days], series
