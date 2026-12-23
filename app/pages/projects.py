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

ALL_MODULES = ("actions", "milestones")  # the modules that still have a page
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
            default=list(ALL_MODULES), format_func=MODULE_LABELS.get,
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


def _open(projects, row: int) -> None:
    """Open the cockpit of the clicked row; the sidebar picker follows."""
    if row >= len(projects):  # the list became shorter since the click
        return
    project = projects[row]
    if project.archived_at is not None:
        st.info(f"{project.business_id} is archived. Reopen it below to see its cockpit.")
        return
    st.session_state[PROJECT_KEY] = project.id
    st.switch_page("pages/cockpit.py")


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
        st.caption("Click a project to open its cockpit.")
        event = st.dataframe(pd.DataFrame([
            {"ID": p.business_id, "Name": p.name, "Track": p.track, "Status": p.status,
             "Priority": p.priority, "Classification": p.data_classification,
             "Next action": p.next_action, "Archived": p.archived_at is not None}
            for p in projects
        ]), hide_index=True, width="stretch", key="pm_projects_table",
            on_select="rerun", selection_mode="single-cell")
        if event.selection.cells:
            _open(projects, event.selection.cells[0][0])
    else:
        st.caption("No projects yet. Use “New project” above.")
    return projects


def _health_panel(session, project) -> None:
    h = health_service.project_health(session, project, date.today(), get_settings().stale_days)
    c1, c2 = st.columns(2)
    c1.metric("Last activity", str(h.last_activity) if h.last_activity else "none recorded")
    c2.metric("Open / overdue actions", f"{h.open_actions} / {h.overdue_actions}")
    if h.stale:
        st.warning("Stale: this Active project has had no recent activity.")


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
        enabled = svc.enabled_modules(project)
        modules = st.multiselect(
            "Enabled modules", list(ALL_MODULES),
            default=[m for m in enabled if m in ALL_MODULES], format_func=MODULE_LABELS.get)
        saved = st.form_submit_button("Save changes")
    if saved:
        try:
            svc.update_project(
                session, project.id, name=name, track=track, data_classification=classification,
                priority=priority, goal=goal or None, definition_of_done=done or None,
                category=category or None, status=status, next_action=next_action or None,
                start_date=start, target_date=target)
            kept = [m for m in enabled if m not in ALL_MODULES]  # not offered, not dropped
            svc.set_modules(session, project.id, modules + kept)
            session.commit()
            st.success("Saved.")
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
