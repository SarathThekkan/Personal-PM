from datetime import date

import streamlit as st

from app import domain
from app.calculations.actions import is_overdue
from app.services import registers as reg
from app.services.errors import ValidationError
from app.ui import components as C
from app.ui import tokens as T
from app.utils.runtime import db_session
from app.utils.ui import require_module, selected_project

COLUMN_LIMIT = 6  # cards shown per column before "Show more"


def _add_form(session, project) -> None:
    with st.expander("New action"), st.form("new_action", clear_on_submit=True):
        title = st.text_input("Title")
        c1, c2, c3 = st.columns(3)
        due = c1.date_input("Due date", value=None)
        priority = c2.selectbox("Priority", ["", *domain.PRIORITIES])
        owner = c3.text_input("Owner")
        status = st.selectbox("Column", domain.BOARD_STATUSES)
        if st.form_submit_button("Add action"):
            try:
                reg.create_action(session, project.id, title, due_date=due,
                                  priority=priority or None, owner=owner or None,
                                  board_status=status)
                session.commit()
                st.rerun()
            except ValidationError as exc:
                session.rollback()
                st.error(str(exc))


def _move(action_id: int) -> None:
    new = st.session_state[f"move_{action_id}"]
    with db_session() as session:
        reg.update_action(session, action_id, board_status=new)


def _card(action, project_name: str, today: date) -> None:
    late = is_overdue(action.due_date, action.board_status, today)
    key = f"pm-overdue-{action.id}" if late else f"pm-card-{action.id}"
    with st.container(border=True, key=key):
        chips = C.status_chip_html(action.priority) if action.priority else ""
        due = ""
        if action.due_date:
            due = C.chip_html(f"due {action.due_date}", "breach" if late else "neutral")
        ai = C.status_chip_html("AI") if action.ai_generated else ""
        st.html(
            f'<div class="pm-cardid">{C.esc(action.business_id)}</div>'
            f'<div class="pm-cardtitle">{C.esc(action.title)}</div>'
            f'<div class="pm-cardmeta">{chips} {due} {ai}</div>'
            f'<div class="pm-cardmeta">{C.esc(project_name)}'
            + (f" · {C.esc(action.owner)}" if action.owner else "") + "</div>")
        st.selectbox("Move to", domain.BOARD_STATUSES,
                     index=domain.BOARD_STATUSES.index(action.board_status),
                     key=f"move_{action.id}", on_change=_move, args=(action.id,),
                     label_visibility="collapsed")


def _kpis(actions, today: date) -> None:
    open_n = sum(a.board_status != "Done" for a in actions)
    late = sum(is_overdue(a.due_date, a.board_status, today) for a in actions)
    blocked = sum(a.board_status == "Blocked" for a in actions)
    done = len(actions) - open_n
    C.kpi_strip([
        C.Kpi("Open", open_n), C.Kpi("Overdue", late, chip="Overdue" if late else None,
                                       context=None if late else "none"),
        C.Kpi("Blocked", blocked), C.Kpi("Done", done),
    ])


def _column(status: str, actions, project_name: str, today: date) -> None:
    items = [a for a in actions if a.board_status == status]
    st.html(f'<div class="pm-colhead" style="--pm-col:{T.BOARD_COLOURS[status]}">'
            f'<span>{C.esc(status)}</span><span class="pm-colcount">{len(items)}</span></div>')
    expanded = st.session_state.get(f"more_{status}", False)
    shown = items if expanded else items[:COLUMN_LIMIT]
    for a in shown:
        _card(a, project_name, today)
    hidden = len(items) - len(shown)
    if hidden > 0 and st.button(f"Show {hidden} more", key=f"showmore_{status}"):
        st.session_state[f"more_{status}"] = True
        st.rerun()


def _show() -> None:
    C.page_header("Action board", "Backlog, Next, In progress, Blocked, Done.")
    with db_session() as session:
        project = selected_project(session)
        if not require_module(project, "actions", "action board"):
            return
        _add_form(session, project)
        actions = reg.list_actions(session, project.id)
        today = date.today()
        _kpis(actions, today)
        cols = st.columns(len(domain.BOARD_STATUSES))
        for col, status in zip(cols, domain.BOARD_STATUSES, strict=True):
            with col:
                _column(status, actions, project.name, today)


_show()
