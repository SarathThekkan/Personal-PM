from datetime import date

import streamlit as st

from app import domain
from app.services import dashboard as dash
from app.services import portfolio as portfolio_service
from app.ui import charts
from app.ui import components as C
from app.ui import tokens as T
from app.utils.runtime import db_session, get_settings

TODAY = date.today()


def _pct(value: float | None) -> str | None:
    return None if value is None else f"{value:g}%"


def _kpis(session) -> None:
    k = dash.portfolio_kpis(session, TODAY, get_settings().stale_days)
    C.kpi_strip([
        C.Kpi("Active projects", k.active),
        C.Kpi("On track", _pct(k.on_track_pct), context="no stale flag, nothing overdue"),
        C.Kpi("Stale", k.stale, chip="Stale" if k.stale else None,
              context=None if k.stale else "none"),
        C.Kpi("Overdue actions", k.overdue_actions, chip="Overdue" if k.overdue_actions else None,
              context=None if k.overdue_actions else "none"),
        C.Kpi("Due in 7 days", k.due_soon),
        C.Kpi("Milestones", f"{k.milestones_achieved} / {k.milestones_total}", context="achieved"),
    ])


def _progress_row(session) -> None:
    left, right = st.columns([2, 1])
    with left, C.card("Project progress"):
        rows = [[C.display(name), C.progress_bar_html(pct), C.display(_pct(pct))]
                for name, pct in dash.project_progress(session)]
        if rows:
            C.table(["Active project", "Actions done", ""], rows)
        else:
            C.empty_state("No active projects.")
    with right, C.card("Projects by status"):
        counts = dash.project_status_counts(session)
        charts.show(charts.donut(counts, str(sum(counts.values())),
                                 {k: T.STATUS[C.status_key(k)][0] for k in counts}),
                    "No projects yet.")


def _flow_row(session) -> None:
    a, b, c = st.columns(3)
    with a, C.card("Action flow"):
        flow = dash.action_flow(session)
        charts.show(charts.donut(flow, str(sum(flow.values())), T.BOARD_COLOURS),
                    "No actions yet.")
    with b, C.card("Done per day (14 days)"):
        days, counts = dash.done_per_day(session, TODAY)
        charts.show(charts.stacked_bars([d.strftime("%d %b") for d in days], {"Done": counts}))
    with c, C.card("Upcoming milestones"):
        rows = [[C.display(m.name), C.display(project), C.display(m.target_date),
                 C.status_chip_html("Overdue" if m.target_date < TODAY else m.status)]
                for m, project in dash.upcoming_milestones(session)]
        if rows:
            C.table(["Milestone", "Project", "Target", "Status"], rows)
        else:
            C.empty_state("No dated milestones are open.")


def _due_and_notes_row(session) -> None:
    left, right = st.columns(2)
    with left, C.card("Overdue and due soon"):
        due = dash.due_soon_and_overdue(session, TODAY)
        rows = [[C.display(a.title), C.display(due.project_names[a.project_id]), C.display(a.due_date),
                 C.status_chip_html("Overdue")] for a in due.overdue]
        rows += [[C.display(a.title), C.display(due.project_names[a.project_id]), C.display(a.due_date),
                  C.status_chip_html("Next")] for a in due.due_soon]
        if rows:
            C.table(["Action", "Project", "Due", "Flag"], rows)
        else:
            C.empty_state("Nothing overdue or due in the next 7 days.")
    with right, C.card("Recent notes"):
        rows = [[C.display(n.day), C.display(n.kind), C.display(n.project), C.display(n.text)]
                for n in dash.recent_notes(session)]
        if rows:
            C.table(["Date", "Type", "Project", "Note"], rows)
        else:
            C.empty_state("No decisions or lessons yet.")


def _filters() -> dict:
    c1, c2, c3 = st.columns(3)
    status = c1.selectbox("Status", ["All", *domain.PROJECT_STATUSES])
    category = c2.text_input("Category")
    cls = c3.selectbox("Data classification", ["All", *domain.CLASSIFICATIONS])
    return {
        "status": None if status == "All" else status,
        "category": category.strip() or None,
        "data_classification": None if cls == "All" else cls,
    }


def _project_table(session) -> None:
    with C.card("Projects"):
        rows = portfolio_service.portfolio_rows(
            session, TODAY, get_settings().stale_days, **_filters())
        if not rows:
            C.empty_state("No personal projects match. Create one on the Projects page.")
            return
        body = []
        for r in rows:
            p = r.project
            flags = C.status_chip_html("Stale") if r.stale else ""
            if r.overdue_actions:
                flags += " " + C.status_chip_html("Overdue")
            body.append([
                f"<strong>{C.display(p.name)}</strong><br>{C.display(p.business_id)}",
                C.status_chip_html(p.status), C.status_chip_html(p.priority),
                C.display(p.next_action), C.display(r.last_activity), str(r.open_actions),
                C.display(None if r.actions_done_pct is None else f"{r.actions_done_pct:g}%"),
                C.display(f"{r.milestones_achieved} / {r.milestones_total}"
                          if r.milestones_total else None),
                C.display(f"{r.next_milestone} ({r.next_milestone_date})"
                          if r.next_milestone else None),
                flags or C.DASH,
            ])
        C.table(["Project", "Status", "Priority", "Next action", "Last activity", "Open",
                 "Done", "Milestones", "Next milestone", "Flags"], body)


def _show() -> None:
    C.page_header("Portfolio", "Personal projects at a glance.")
    with db_session() as session:
        _kpis(session)
        _progress_row(session)
        _flow_row(session)
        _due_and_notes_row(session)
        _project_table(session)


_show()
