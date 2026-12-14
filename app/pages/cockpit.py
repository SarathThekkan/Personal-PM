from datetime import date

import streamlit as st

from app.services import dashboard as dash
from app.ui import charts
from app.ui import components as C
from app.ui import tokens as T
from app.utils.runtime import db_session, get_settings
from app.utils.ui import selected_project

TODAY = date.today()


def _header(project) -> None:
    C.page_header(project.name, f"{project.business_id} · {project.category or 'no category'}",
                  [project.status, project.priority])
    if project.goal:
        st.caption(f"Goal: {project.goal}")
    st.info(f"Next action: {project.next_action or 'not set yet'}", icon=":material/arrow_forward:")


def _kpis(session, project) -> None:
    k = dash.cockpit_kpis(session, project.id, TODAY, get_settings().stale_days)
    C.kpi_strip([
        C.Kpi("Actions done", None if k.actions_done_pct is None else f"{k.actions_done_pct:g}%",
              context=f"{k.actions_done} of {k.actions_total}"),
        C.Kpi("Milestones", f"{k.milestones_achieved} / {k.milestones_total}",
              context="achieved"),
        C.Kpi("Open actions", k.open_actions),
        C.Kpi("Overdue actions", k.overdue_actions, chip="Overdue" if k.overdue_actions else None,
              context=None if k.overdue_actions else "none"),
        C.Kpi("Due in 7 days", k.due_soon),
        C.Kpi("Last activity", f"{k.last_activity:%d %b}" if k.last_activity else None,
              context="stale" if k.stale else None),
    ])


def _milestones(tl) -> None:
    """Completion first; dated milestones on a timeline, undated ones as a list."""
    if not tl.total:
        C.empty_state("No milestones yet.")
        return
    st.html(f"<p>{tl.achieved} of {tl.total} achieved ({tl.completion_pct:g}%)</p>"
            + C.progress_bar_html(tl.completion_pct))
    if tl.rows:
        charts.show(charts.timeline(tl.rows, today=TODAY), "")
    if tl.undated:
        if tl.rows:
            st.caption("Without a target date:")
        C.table(["Milestone", "Status"],
                [[C.esc(name), C.status_chip_html(status)] for name, status in tl.undated])


def _middle(session, project) -> None:
    left, right = st.columns([2, 1])
    with left, C.card("Milestones"):
        _milestones(dash.milestone_timeline(session, project.id))
    with right, C.card("Action flow"):
        flow = dash.action_flow(session, project.id)
        charts.show(charts.donut(flow, str(sum(flow.values())), T.BOARD_COLOURS),
                    "No actions yet.")


def _activity(session, project) -> None:
    a, b, c = st.columns(3)
    with a, C.card("Actions: done against scope"):
        periods, done, scope = dash.burnup(session, TODAY, project_id=project.id)
        charts.show(charts.burnup(periods, done, scope) if any(scope) else None, "No actions yet.")
    with b, C.card("Done per day (14 days)"):
        days, counts = dash.done_per_day(session, TODAY, project_id=project.id)
        charts.show(charts.stacked_bars([d.strftime("%d %b") for d in days], {"Done": counts}))
    with c, C.card("Overdue and due soon"):
        due = dash.due_soon_and_overdue(session, TODAY, project_id=project.id)
        rows = [[C.display(x.title), C.display(x.due_date), C.status_chip_html("Overdue")]
                for x in due.overdue]
        rows += [[C.display(x.title), C.display(x.due_date), C.status_chip_html("Next")]
                 for x in due.due_soon]
        if rows:
            C.table(["Action", "Due", "Flag"], rows)
        else:
            C.empty_state("Nothing overdue or due in the next 7 days.")


def _notes(session, project) -> None:
    with C.card("Notes: recent decisions and lessons"):
        rows = [[C.display(n.day), C.display(n.kind), C.display(n.text)]
                for n in dash.recent_notes(session, project.id)]
        if rows:
            C.table(["Date", "Type", "Note"], rows)
        else:
            C.empty_state("No decisions or lessons yet.")


def _show() -> None:
    with db_session() as session:
        project = selected_project(session)
        if project is None:
            C.page_header("Project cockpit", "Pick a project in the sidebar.")
            C.empty_state("Select a project to see its cockpit.")
            return
        if project.track != "Personal":
            C.page_header(project.name, "The cockpit covers Personal projects for now.")
            C.empty_state("Only Personal projects have a cockpit.")
            return
        _header(project)
        _kpis(session, project)
        _middle(session, project)
        _activity(session, project)
        _notes(session, project)


_show()
