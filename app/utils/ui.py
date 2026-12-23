"""Streamlit helpers shared by pages. UI plumbing only, no business rules."""
from __future__ import annotations

import streamlit as st

from app.database.models import Project
from app.services import projects as project_service
from app.utils.runtime import db_session

PROJECT_KEY = "selected_project_id"
PICKER_KEY = "pm_project_picker"
ALL_PROJECTS = 0  # picker value; None would mean "nothing selected" to Streamlit


def current_project_id() -> int | None:
    return st.session_state.get(PROJECT_KEY)


def _store_choice() -> None:
    st.session_state[PROJECT_KEY] = st.session_state[PICKER_KEY] or None


def project_selector() -> None:
    """Sidebar selector; stores the chosen project's internal ID in session state.

    The fixed key matters: without it the widget's identity followed `index`, so every choice
    made a new widget and the next click was lost. PROJECT_KEY stays separate because pages set
    it too, which Streamlit forbids for the key of a widget already drawn."""
    with db_session() as session:
        labels = {ALL_PROJECTS: "All projects"}
        for p in project_service.list_projects(session):
            labels[p.id] = f"{p.business_id} · {p.name}"
    current = current_project_id()
    st.session_state[PROJECT_KEY] = current if current in labels else None
    st.session_state[PICKER_KEY] = st.session_state[PROJECT_KEY] or ALL_PROJECTS
    st.sidebar.selectbox("Project", list(labels), key=PICKER_KEY, format_func=labels.get,
                         on_change=_store_choice)


def require_project(project: Project | None) -> bool:
    if project is None:
        st.info("Select a project in the sidebar to see this page.")
        return False
    return True


def page_header(title: str, caption: str | None = None) -> None:
    from app.ui import components as C
    C.page_header(title, caption)


def selected_project(session) -> Project | None:
    pid = current_project_id()
    return project_service.get_project(session, pid) if pid is not None else None


def require_module(project: Project | None, module: str, label: str) -> bool:
    """True when a project is selected and the module is enabled for it."""
    if not require_project(project):
        return False
    if not project_service.module_enabled(project, module):
        st.warning(f"The {label} module is not enabled for {project.business_id}. "
                   "Enable it on the Projects page.")
        return False
    return True
