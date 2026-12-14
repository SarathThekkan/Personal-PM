from datetime import date

import streamlit as st

from app import domain
from app.services import dashboard as dash
from app.services import portfolio as portfolio_service
from app.services import projects as project_service
from app.services import registers as reg
from app.services.errors import NotFoundError, ValidationError
from app.ui import charts
from app.ui import components as C
from app.ui import tokens as T
from app.utils.notices import pending_notice
from app.utils.runtime import db_session, get_settings
from app.utils.ui import PROJECT_KEY

TODAY = date.today()


def _money(value: float | None) -> str | None:
    return None if value is None else f"{value:,.2f}"


def _kpis(session) -> None:
    k = dash.portfolio_kpis(session, TODAY, get_settings().stale_days)
    spend_ctx = (f"of {_money(k.month_budget)} budget" if k.month_budget is not None
                 else "no budget set")
    C.kpi_strip([
        C.Kpi("Active projects", k.active),
        C.Kpi("On track", None if k.on_track_pct is None else f"{k.on_track_pct:g}%",
              context="no stale flag, nothing overdue"),
        C.Kpi("Stale", k.stale, chip="Stale" if k.stale else None,
              context=None if k.stale else "none"),
        C.Kpi("Overdue actions", k.overdue_actions, chip="Overdue" if k.overdue_actions else None,
              context=None if k.overdue_actions else "none"),
        C.Kpi("Outputs to review", k.outputs_to_review),
        C.Kpi("AI spend this month", _money(k.month_spend), context=spend_ctx),
    ])


def _usage_row(session) -> None:
    left, right = st.columns([2, 1])
    with left, C.card("Sessions per week by tool"):
        ws = dash.sessions_per_week(session, TODAY)
        charts.show(charts.stacked_bars(ws.periods, ws.series), "No AI sessions logged yet.")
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
    with c, C.card("AI spend by month"):
        sm = dash.spend_by_month(session, TODAY)
        charts.show(charts.budget_bars(sm.months, sm.values, sm.budget), "No spend recorded.")


def _due_lists(session) -> None:
    due = dash.due_soon_and_overdue(session, TODAY)
    with C.card("Overdue and due soon"):
        rows = [[C.display(a.title), C.display(due.project_names[a.project_id]), C.display(a.due_date),
                 C.status_chip_html("Overdue")] for a in due.overdue]
        rows += [[C.display(a.title), C.display(due.project_names[a.project_id]), C.display(a.due_date),
                  C.status_chip_html("Next")] for a in due.due_soon]
        if rows:
            C.table(["Action", "Project", "Due", "Flag"], rows)
        else:
            C.empty_state("Nothing overdue or due in the next 7 days.")


def _filters(session) -> dict:
    tools = [t.name for t in reg.list_tools(session)]
    c1, c2, c3, c4 = st.columns(4)
    status = c1.selectbox("Status", ["All", *domain.PROJECT_STATUSES])
    category = c2.text_input("Category")
    tool = c3.selectbox("AI tool", ["All", *tools])
    cls = c4.selectbox("Data classification", ["All", *domain.CLASSIFICATIONS])
    return {
        "status": None if status == "All" else status,
        "category": category.strip() or None,
        "tool": None if tool == "All" else tool,
        "data_classification": None if cls == "All" else cls,
    }


def _project_table(session) -> None:
    with C.card("Projects"):
        rows = portfolio_service.portfolio_rows(
            session, TODAY, get_settings().stale_days, **_filters(session))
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
                C.display(", ".join(r.tools[:3])), C.display(_money(r.month_spend)),
                flags or C.DASH,
            ])
        C.table(["Project", "Status", "Priority", "Next action", "Last activity", "Open",
                 "Done", "Milestones", "Next milestone", "Tools", "Spend (month)", "Flags"], body)


def _quick_capture(session) -> None:
    projects = project_service.list_projects(session, track="Personal")
    tools = {t.name: t.id for t in reg.list_tools(session)}
    with st.expander("Quick capture: log an AI session"):
        if not projects:
            st.caption("Create a personal project first.")
            return
        labels = {f"{p.business_id} · {p.name}": p.id for p in projects}
        with st.form("quick_capture", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            project = c1.selectbox("Project", list(labels))
            when = c2.date_input("Date", value=TODAY)
            tool = c3.selectbox("Tool", list(tools) if tools else [])
            new_tool = st.text_input("…or a new tool name")
            summary = st.text_area("Summary")
            if st.form_submit_button("Log session"):
                try:
                    pid = labels[project]
                    tool_id = (reg.get_or_create_tool(session, new_tool).id if new_tool.strip()
                               else tools.get(tool))
                    if tool_id is None:
                        raise ValidationError("tool is required")
                    reg.create_session(session, pid, when, tool_id, summary)
                    reg.set_project_tool(session, pid, tool_id)
                    session.commit()
                    st.session_state[PROJECT_KEY] = pid
                    st.success("Session logged.")
                    st.rerun()
                except (ValidationError, NotFoundError) as exc:
                    session.rollback()
                    st.error(str(exc))


def _show() -> None:
    C.page_header("Portfolio", "Personal projects at a glance.")
    with db_session() as session:
        pending_notice(session)
        _kpis(session)
        _usage_row(session)
        _flow_row(session)
        _due_lists(session)
        _project_table(session)
        _quick_capture(session)


_show()
