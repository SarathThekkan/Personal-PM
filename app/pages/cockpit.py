from datetime import date

import streamlit as st

from app.services import dashboard as dash
from app.ui import charts
from app.ui import components as C
from app.ui import tokens as T
from app.utils.notices import pending_notice
from app.utils.runtime import db_session, get_settings
from app.utils.ui import selected_project

TODAY = date.today()


def _money(value: float | None) -> str | None:
    return None if value is None else f"{value:,.2f}"


def _header(project) -> None:
    C.page_header(project.name, f"{project.business_id} · {project.category or 'no category'}",
                  [project.status, project.priority])
    if project.goal:
        st.caption(f"Goal: {project.goal}")
    st.info(f"Next action: {project.next_action or 'not set yet'}", icon=":material/arrow_forward:")


def _kpis(session, project) -> None:
    k = dash.cockpit_kpis(session, project.id, TODAY, get_settings().stale_days)
    minutes = k.minutes_logged
    time_value = None if minutes is None else f"{minutes // 60} h {minutes % 60:02d} min"
    time_ctx = (f"{k.sessions_without_duration} session(s) without duration"
                if k.sessions_without_duration else None)
    budget = f"of {_money(k.month_budget)} budget" if k.month_budget is not None else "no budget set"
    C.kpi_strip([
        C.Kpi("Actions done", None if k.actions_done_pct is None else f"{k.actions_done_pct:g}%",
              context=f"{k.actions_done} of {k.actions_total}"),
        C.Kpi("Milestones", f"{k.milestones_achieved} / {k.milestones_total}",
              context="achieved"),
        C.Kpi("Last activity", k.last_activity, context="stale" if k.stale else None),
        C.Kpi("Time logged", time_value, context=time_ctx),
        C.Kpi("Outputs to review", k.outputs_to_review),
        C.Kpi("AI spend this month", _money(k.month_spend), context=budget),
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
    left, right = st.columns(2)
    with left, C.card("Milestones"):
        _milestones(dash.milestone_timeline(session, project.id))
    with right, C.card("Outputs by verification"):
        counts = dash.outputs_by_verification(session, project.id)
        colours = {"Not reviewed": T.STATUS["warning"][0], "Reviewed": T.STATUS["info"][0],
                   "Tested": T.STATUS["good"][0], "Accepted": T.STATUS["good"][0]}
        charts.show(charts.donut(counts, str(sum(counts.values())), colours), "No outputs yet.")


def _bottom(session, project) -> None:
    a, b, c = st.columns(3)
    with a, C.card("Actions: done against scope"):
        periods, done, scope = dash.burnup(session, TODAY, project_id=project.id)
        charts.show(charts.burnup(periods, done, scope), "No actions yet.")
    with b, C.card("Sessions per week by tool"):
        ws = dash.sessions_per_week(session, TODAY, project_id=project.id)
        charts.show(charts.stacked_bars(ws.periods, ws.series), "No AI sessions logged yet.")
    with c, C.card("Recent decisions"):
        rows = [[C.display(d.business_id), C.display(d.decision)]
                for d in dash.recent_decisions(session, project.id)]
        if rows:
            C.table(["ID", "Decision"], rows)
        else:
            C.empty_state("No decisions recorded.")


def _sessions(session, project) -> None:
    with C.card("Recent sessions"):
        rows = [[C.display(s.session_date), C.display(s.tool.name), C.display(s.outcome_summary),
                 C.display(s.duration_minutes), C.status_chip_html("AI") if s.ai_generated else C.DASH]
                for s in dash.recent_sessions(session, project.id)]
        if rows:
            C.table(["Date", "Tool", "Outcome", "Minutes", "Source"], rows)
        else:
            C.empty_state("No AI sessions logged for this project.")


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
        pending_notice(session, project.id)
        _kpis(session, project)
        _middle(session, project)
        _bottom(session, project)
        _sessions(session, project)


_show()
