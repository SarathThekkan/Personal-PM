from datetime import date

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from app.services import dashboard as dash
from app.services import notes
from app.services import registers as reg
from app.services.errors import NotFoundError, ValidationError
from app.ui import charts
from app.ui import components as C
from app.ui import tokens as T
from app.utils.runtime import db_session, get_settings
from app.utils.ui import selected_project

TODAY = date.today()
NOTE_STATE = "pm_note_state"  # (project id, saved?) of the latest autosave
ENTRY_ERROR = "pm_entry_error"
NEXT_MILESTONES = 5  # shown before "Show all"
ATTENTION_ROWS = 6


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
        C.Kpi("Overdue / due in 7 days", f"{k.overdue_actions} / {k.due_soon}",
              chip="Overdue" if k.overdue_actions else None,
              context=None if k.overdue_actions else "nothing overdue"),
        C.Kpi("Last activity", f"{k.last_activity:%d %b}" if k.last_activity else None,
              context="stale" if k.stale else None),
    ])


def _milestones(tl, project_id: int) -> None:
    """Completion first, then the next open milestones: dated on a timeline, undated listed."""
    if not tl.total:
        C.empty_state("No milestones yet.")
        return
    st.html(f"<p>{tl.achieved} of {tl.total} achieved ({tl.completion_pct:g}%)</p>"
            + C.progress_bar_html(tl.completion_pct))
    shown = tl.next_open(NEXT_MILESTONES)
    if len(shown.rows) + len(shown.undated) < tl.total and st.toggle(
            f"Show all {tl.total} milestones", key=f"pm_all_milestones_{project_id}"):
        shown = tl
    if shown.rows:
        charts.show(charts.timeline(shown.rows, today=TODAY), "")
        C.legend([("Planned", T.SERIES[0]), ("Achieved", T.STATUS["good"][0]),
                  ("Missed", T.STATUS["breach"][0])])
        st.caption("The dashed red line is today.")
    if shown.undated:
        if shown.rows:
            st.caption("Without a target date:")
        C.table(["Milestone", "Status"],
                [[C.esc(name), C.status_chip_html(status)] for name, status in shown.undated])


def _attention(session, project) -> None:
    due = dash.due_soon_and_overdue(session, TODAY, project_id=project.id)
    rows = [[C.display(a.title), C.date_html(a.due_date), C.status_chip_html("Overdue")]
            for a in due.overdue]
    rows += [[C.display(a.title), C.date_html(a.due_date), C.chip_html("Due soon", "info")]
             for a in due.due_soon]
    if not rows:
        C.empty_state("Nothing overdue or due in the next 7 days.")
        return
    C.table(["Action", "Due", "Flag"], rows[:ATTENTION_ROWS])
    if len(rows) > ATTENTION_ROWS:
        st.caption(f"{len(rows) - ATTENTION_ROWS} more on the Action board.")


def _plan_row(session, project) -> None:
    left, right = st.columns([3, 2])
    with left, C.card("Milestones"):
        _milestones(dash.milestone_timeline(session, project.id), project.id)
    with right, C.card("Overdue and due soon"):
        _attention(session, project)


def _actions_row(session, project) -> None:
    flow = dash.action_flow(session, project.id)
    total, done = sum(flow.values()), flow["Done"]
    left, right = st.columns(2)
    with left, C.card("Actions by status"):
        charts.show(charts.status_bars(flow, T.BOARD_COLOURS), "No actions yet.")
    with right, C.card("Actions: done against scope"):
        if total:
            st.html(f"<p>{done} of {total} done, {total - done} left</p>")
        periods, done_by_week, scope = dash.burnup(session, TODAY, project_id=project.id)
        charts.show(charts.burnup(periods, done_by_week, scope) if any(scope) else None,
                    "No actions yet.")


def _add_entry(project_id: int, kind_key: str, text_key: str) -> None:
    """Save a decision or lesson; the text box is cleared only when it was stored."""
    create = reg.create_decision if st.session_state[kind_key] == "Decision" else reg.create_lesson
    day = "decided_on" if st.session_state[kind_key] == "Decision" else "recorded_on"
    try:
        with db_session() as session:
            create(session, project_id, st.session_state[text_key], **{day: date.today()})
        st.session_state[text_key] = ""
    except ValidationError:
        st.session_state[ENTRY_ERROR] = "Write the decision or lesson first."
    except (NotFoundError, SQLAlchemyError):
        st.session_state[ENTRY_ERROR] = "It could not be saved. Your text is still here."


def _entry_form(project) -> None:
    kind_key, text_key = f"pm_entry_kind_{project.id}", f"pm_entry_{project.id}"
    with st.form(f"pm_entry_form_{project.id}", border=False):
        st.radio("Type", ["Decision", "Lesson"], key=kind_key, horizontal=True)
        st.text_input("New decision or lesson", key=text_key)
        st.form_submit_button("Add", on_click=_add_entry,
                              args=(project.id, kind_key, text_key))
    if error := st.session_state.pop(ENTRY_ERROR, None):
        st.error(error)


def _notes(session, project) -> None:
    with C.card("Notes: recent decisions and lessons"):
        rows = [[C.date_html(n.day), C.display(n.kind), C.display(n.text)]
                for n in dash.recent_notes(session, project.id)]
        if rows:
            C.table(["Date", "Type", "Note"], rows)
        else:
            C.empty_state("No decisions or lessons yet.")
        _entry_form(project)


def _save_note(project_id: int, key: str) -> None:
    try:
        with db_session() as session:
            notes.save_note(session, project_id, st.session_state[key])
        st.session_state[NOTE_STATE] = (project_id, True)
    except (NotFoundError, SQLAlchemyError):
        st.session_state[NOTE_STATE] = (project_id, False)


def _sticky_note(session, project) -> None:
    """Floating note, bottom right. The widget key is per project, so switching reloads it."""
    key = f"pm_note_{project.id}"
    if key not in st.session_state:
        st.session_state[key] = notes.get_note(session, project.id)
    state = st.session_state.pop(NOTE_STATE, None)
    with st.container(key="pm-sticky"), st.popover("Note", icon=":material/sticky_note_2:"):
        st.text_area("Sticky note", key=key, height=220, on_change=_save_note,
                     args=(project.id, key), placeholder=f"Notes for {project.name}")
        if state == (project.id, True):
            st.caption("Saved")
        elif state == (project.id, False):
            st.error("The note could not be saved. Copy your text and try again.")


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
        _plan_row(session, project)
        _actions_row(session, project)
        _notes(session, project)
        _sticky_note(session, project)


_show()
