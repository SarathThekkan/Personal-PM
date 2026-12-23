"""Aggregates for the Portfolio and Project cockpit pages (UI spec 7). Read-only. Unknown stays
unknown: no data gives None or an empty list, never a made-up zero. Archived records and
archived projects are excluded."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app import domain
from app.calculations import actions as action_calc
from app.calculations import dashboard as calc
from app.database.models import Action, Milestone
from app.services import health as health_service
from app.services import milestones as milestone_service
from app.services import projects as project_service
from app.services import registers as reg


def scope_ids(session: Session, project_id: int | None) -> list[int]:
    """One project, or every active-record (non-archived) Personal project."""
    if project_id is not None:
        project_service.get_project(session, project_id)
        return [project_id]
    return [p.id for p in project_service.list_projects(session, track="Personal")]


def _actions(session: Session, ids: list[int]) -> list[Action]:
    return [a for pid in ids for a in reg.list_actions(session, pid)]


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
    # work recorded after it was finished belongs to the scope from the day it was done
    scope = calc.cumulative_until(
        [min(a.created_at, a.completed_at or a.created_at) for a in actions], ends)
    return [s.strftime("%d %b") for s in starts], done, scope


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


@dataclass
class PortfolioKpis:
    active: int
    on_track_pct: float | None
    stale: int
    overdue_actions: int
    due_soon: int
    milestones_achieved: int
    milestones_total: int


def portfolio_kpis(session: Session, today: date, stale_days: int) -> PortfolioKpis:
    projects = project_service.list_projects(session, track="Personal")
    active = [p for p in projects if p.status == "Active"]
    stale = on_track = 0
    for p in active:
        h = health_service.project_health(session, p, today, stale_days)
        stale += h.stale
        on_track += (not h.stale) and h.overdue_actions == 0
    # overdue and due soon count across every non-archived Personal project, not only Active ones
    due = due_soon_and_overdue(session, today)
    milestones = [m for p in projects for m in milestone_service.list_milestones(session, p.id)]
    return PortfolioKpis(len(active), calc.percent(on_track, len(active)), stale, len(due.overdue),
                         len(due.due_soon), sum(m.status == "Achieved" for m in milestones),
                         len(milestones))


def project_progress(session: Session) -> list[tuple[str, float | None]]:
    """Share of actions done per Active project; None when a project has no actions."""
    rows = []
    for p in project_service.list_projects(session, track="Personal", status="Active"):
        actions = reg.list_actions(session, p.id)
        done = sum(a.board_status == "Done" for a in actions)
        rows.append((p.name, calc.percent(done, len(actions))))
    return rows


def upcoming_milestones(session: Session, project_id: int | None = None,
                        limit: int = 5) -> list[tuple[Milestone, str]]:
    """Open milestones with a target date, soonest (including overdue) first."""
    found = []
    for pid in scope_ids(session, project_id):
        name = project_service.get_project(session, pid).name
        found += [(m, name) for m in milestone_service.list_milestones(session, pid)
                  if m.status in ("Planned", "In progress") and m.target_date]
    return sorted(found, key=lambda row: (row[0].target_date, row[0].id))[:limit]


@dataclass(frozen=True)
class Note:
    day: date
    kind: str  # "Decision" or "Lesson"
    project: str
    text: str


def recent_notes(session: Session, project_id: int | None = None, limit: int = 5) -> list[Note]:
    """Latest decisions and lessons, newest first."""
    notes = []  # (day, entered at, note): several entries of one day show the latest first
    for pid in scope_ids(session, project_id):
        name = project_service.get_project(session, pid).name
        notes += [(d.decided_on or calc.as_date(d.created_at), d.created_at,
                   "Decision", name, d.decision) for d in reg.list_decisions(session, pid)]
        notes += [(le.recorded_on or calc.as_date(le.created_at), le.created_at,
                   "Lesson", name, le.lesson) for le in reg.list_lessons(session, pid)]
    notes.sort(key=lambda n: n[:2], reverse=True)
    return [Note(day, kind, name, text) for day, _, kind, name, text in notes[:limit]]


@dataclass
class CockpitKpis:
    actions_done_pct: float | None
    actions_done: int
    actions_total: int
    open_actions: int
    overdue_actions: int
    due_soon: int
    milestones_achieved: int
    milestones_total: int
    last_activity: date | None
    stale: bool


def cockpit_kpis(session: Session, project_id: int, today: date, stale_days: int) -> CockpitKpis:
    project = project_service.get_project(session, project_id)
    actions = reg.list_actions(session, project_id)
    done = sum(a.board_status == "Done" for a in actions)
    due = due_soon_and_overdue(session, today, project_id=project_id)
    milestones = milestone_service.list_milestones(session, project_id)
    health = health_service.project_health(session, project, today, stale_days)
    return CockpitKpis(
        calc.percent(done, len(actions)), done, len(actions), len(actions) - done,
        len(due.overdue), len(due.due_soon),
        sum(m.status == "Achieved" for m in milestones), len(milestones),
        health.last_activity, health.stale)


@dataclass
class CockpitTimeline:
    rows: list[dict]  # name, start, end, status (for charts.timeline)
    undated: list[tuple[str, str]]  # (name, status) of milestones without a target date
    achieved: int
    total: int

    def next_open(self, limit: int) -> CockpitTimeline:
        """Only the first `limit` milestones still open, dated ones first. Counts stay whole."""
        rows = [r for r in self.rows if not r["achieved"]][:limit]
        undated = [u for u in self.undated if u[1] != "Achieved"][:limit - len(rows)]
        return replace(self, rows=rows, undated=undated)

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
                     "achieved": m.status == "Achieved",
                     "milestone": m.start_date is None})
    rows.sort(key=lambda r: r["start"])
    achieved = sum(1 for m in milestones if m.status == "Achieved")
    return CockpitTimeline(rows, undated, achieved, len(milestones))
