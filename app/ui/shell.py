"""Navigation shell (UI spec section 6): sections, Material icons, module visibility."""
from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from app.database.models import Project
from app.ui import components as C

LOGO = Path(__file__).resolve().parents[1] / "static" / "logo.svg"


@dataclass(frozen=True)
class NavItem:
    path: str
    title: str
    icon: str  # Material icon name; shown as :material/<name>:
    default: bool = False


SECTIONS: tuple[tuple[str, tuple[NavItem, ...]], ...] = (
    ("Overview", (
        NavItem("views/home.py", "Portfolio", "dashboard", True),
        NavItem("views/alerts.py", "Alerts", "notifications"),
        NavItem("views/weekly.py", "Weekly review", "event_note"),
    )),
    ("Work", (
        NavItem("views/projects.py", "Projects", "folder"),
        NavItem("views/cockpit.py", "Project cockpit", "monitoring"),
        NavItem("views/actions.py", "Action board", "view_kanban"),
        NavItem("views/milestones.py", "Milestones", "flag"),
    )),
    ("Settings", (
        NavItem("views/settings.py", "Export and backup", "settings"),
    )),
)


def all_items() -> list[NavItem]:
    return [item for _section, items in SECTIONS for item in items]


def visible_sections(project: Project | None,
                     released: Collection[str] | None = None) -> list[tuple[str, list[NavItem]]]:
    """Sections shown for the selected project (all pages are always visible)."""
    return [(section, list(items)) for section, items in SECTIONS]


def build_navigation(project: Project | None):
    pages = {
        section: [st.Page(i.path, title=i.title, icon=f":material/{i.icon}:", default=i.default)
                  for i in items]
        for section, items in visible_sections(project)
    }
    return st.navigation(pages, expanded=True)


def show_logo() -> None:
    st.logo(str(LOGO), size="large")
    C.inject_css()
