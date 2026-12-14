"""Streamlit helpers shared by pages. UI plumbing only, no business rules."""
from __future__ import annotations

import streamlit as st

from app.database.models import Project
from app.services import projects as project_service
from app.utils.runtime import db_session

PROJECT_KEY = "selected_project_id"


def current_project_id() -> int | None:
    return st.session_state.get(PROJECT_KEY)


def project_selector() -> None:
    """Sidebar selector; stores the chosen project's internal ID in session state."""
    with db_session() as session:
        projects = project_service.list_projects(session)
        options: dict[str, int | None] = {"All projects": None}
        for p in projects:
            options[f"{p.business_id} · {p.name}"] = p.id
    labels = list(options)
    current = current_project_id()
    index = next((i for i, label in enumerate(labels) if options[label] == current), 0)
    choice = st.sidebar.selectbox("Project", labels, index=index)
    st.session_state[PROJECT_KEY] = options[choice]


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


def classification_banner(project: Project) -> None:
    """Show the project's data classification when AI session or link records are created (PAI-017)."""
    st.caption(f"Data classification: **{project.data_classification}**. "
               "Do not record secrets, keys or transcripts here.")


def ai_badge(record) -> str:
    return "AI-generated" if getattr(record, "ai_generated", False) else ""
