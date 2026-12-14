from datetime import date

import pandas as pd
import streamlit as st

from app import domain
from app.services import health as health_service
from app.services import projects as svc
from app.services.errors import NotFoundError, ValidationError
from app.utils.runtime import db_session, get_settings
from app.utils.ui import PROJECT_KEY, page_header

page_header("Projects", "Create, edit, archive and reopen projects.")

ALL_MODULES = domain.PERSONAL_MODULES
MODULE_LABELS = {m: m.replace("_", " ").title() for m in ALL_MODULES}


def _create_form() -> None:
    with st.expander("New project", expanded=False), st.form("new_project", clear_on_submit=True):
        name = st.text_input("Name")
        _, c2, c3 = st.columns(3)
        track = "Personal"
        classification = c2.selectbox("Data classification", domain.CLASSIFICATIONS, index=1)
        priority = c3.selectbox("Priority", domain.PRIORITIES, index=1)
        goal = st.text_area("Goal or problem statement")
        done = st.text_area("Definition of done")
        c4, c5 = st.columns(2)
        category = c4.text_input("Category")
        status = c5.selectbox("Status", domain.PROJECT_STATUSES)
        next_action = st.text_input("Next action")
        c6, c7 = st.columns(2)
        start = c6.date_input("Start date", value=None)
        target = c7.date_input("Target date (optional)", value=None)
        modules = st.multiselect(
            "Enabled modules", list(ALL_MODULES),
            default=list(domain.DEFAULT_PERSONAL_MODULES), format_func=MODULE_LABELS.get,
            help="Modules that do not belong to the chosen track are ignored.",
        )
        if st.form_submit_button("Create project"):
            modules = [m for m in modules if m in domain.MODULES_BY_TRACK[track]]
            try:
                with db_session() as session:
                    p = svc.create_project(
                        session, name=name, track=track, data_classification=classification,
                        priority=priority, goal=goal or None, definition_of_done=done or None,
                        category=category or None, status=status, next_action=next_action or None,
                        start_date=start, target_date=target, modules=modules,
                    )
                    st.session_state[PROJECT_KEY] = p.id
                    created = p.business_id
                st.success(f"Created {created}.")
                st.rerun()
            except ValidationError as exc:
                st.error(str(exc))


def _table(session) -> list:
    c1, _, c3 = st.columns(3)
    status = c1.selectbox("Filter by status", ["All", *domain.PROJECT_STATUSES])
    track = "All"
    archived = c3.checkbox("Show archived")
    projects = svc.list_projects(
        session, status=None if status == "All" else status,
        track=None if track == "All" else track, include_archived=archived,
    )
    if projects:
        st.dataframe(pd.DataFrame([
            {"ID": p.business_id, "Name": p.name, "Track": p.track, "Status": p.status,
             "Priority": p.priority, "Classification": p.data_classification,
             "Next action": p.next_action, "Archived": p.archived_at is not None}
            for p in projects
        ]), hide_index=True, width="stretch")
    else:
        st.caption("No projects yet. Use “New project” above.")
    return projects


def _health_panel(session, project) -> None:
    h = health_service.project_health(session, project, date.today(), get_settings().stale_days)
    c1, c2, c3 = st.columns(3)
    c1.metric("Last activity", str(h.last_activity) if h.last_activity else "none recorded")
    c2.metric("Time spent (min)", h.minutes_spent if h.minutes_spent is not None else "unknown")
    c3.metric("Open / overdue actions", f"{h.open_actions} / {h.overdue_actions}")
    if h.stale:
        st.warning("Stale: this Active project has had no recent activity.")
    if h.sessions_without_duration:
        st.caption(f"{h.sessions_without_duration} session(s) have no recorded duration "
                   "(incomplete data, not zero).")


def _edit_form(session, project) -> None:
    st.subheader(f"{project.business_id} · {project.name}")
    _health_panel(session, project)
    if project.archived_at is not None:
        st.warning("This project is archived.")
        if st.button("Reopen project"):
            svc.reopen_project(session, project.id)
            session.commit()
            st.rerun()
        return
    with st.form(f"edit_{project.id}"):
        name = st.text_input("Name", project.name)
        _, c2, c3 = st.columns(3)
        track = project.track
        classification = c2.selectbox(
            "Data classification", domain.CLASSIFICATIONS,
            index=domain.CLASSIFICATIONS.index(project.data_classification))
        priority = c3.selectbox("Priority", domain.PRIORITIES,
                                index=domain.PRIORITIES.index(project.priority))
        goal = st.text_area("Goal or problem statement", project.goal or "")
        done = st.text_area("Definition of done", project.definition_of_done or "")
        c4, c5 = st.columns(2)
        category = c4.text_input("Category", project.category or "")
        status = c5.selectbox("Status", domain.PROJECT_STATUSES,
                              index=domain.PROJECT_STATUSES.index(project.status))
        next_action = st.text_input("Next action", project.next_action or "")
        c6, c7 = st.columns(2)
        start = c6.date_input("Start date", value=project.start_date)
        target = c7.date_input("Target date (optional)", value=project.target_date)
        modules = st.multiselect(
            "Enabled modules", list(domain.MODULES_BY_TRACK[project.track]),
            default=svc.enabled_modules(project), format_func=MODULE_LABELS.get)
        saved = st.form_submit_button("Save changes")
    if saved:
        try:
            svc.update_project(
                session, project.id, name=name, track=track, data_classification=classification,
                priority=priority, goal=goal or None, definition_of_done=done or None,
                category=category or None, status=status, next_action=next_action or None,
                start_date=start, target_date=target)
            svc.set_modules(session, project.id, modules)
            session.commit()
            st.success("Saved.")
            if status == "Completed":
                for out in health_service.unreviewed_outputs(session, project.id):
                    st.warning(f"Output {out.business_id} “{out.title}” is still Not reviewed.")
        except ValidationError as exc:
            session.rollback()
            st.error(str(exc))
    if st.button("Archive project"):
        svc.archive_project(session, project.id)
        session.commit()
        st.rerun()


def _show() -> None:
    _create_form()
    with db_session() as session:
        projects = _table(session)
        if projects:
            labels = {f"{p.business_id} · {p.name}": p.id for p in projects}
            choice = st.selectbox("Edit project", list(labels))
            try:
                _edit_form(session, svc.get_project(session, labels[choice]))
            except NotFoundError:
                st.error("Project not found.")


_show()
