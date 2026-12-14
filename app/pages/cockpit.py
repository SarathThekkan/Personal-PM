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
        _entry_form(project)
        rows = [[C.display(n.day), C.display(n.kind), C.display(n.text)]
                for n in dash.recent_notes(session, project.id)]
        if rows:
            C.table(["Date", "Type", "Note"], rows)
        else:
            C.empty_state("No decisions or lessons yet.")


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
        _middle(session, project)
        _activity(session, project)
        _notes(session, project)
        _sticky_note(session, project)


_show()
