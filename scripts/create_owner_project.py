"""Create the owner's real project PER-001 "Personal PM build" in the real data folder.

Safe to re-run: does nothing if PER-001 already exists. The data folder comes from
PERSONAL_PM_DATA_DIR, config.local.toml, or ../PersonalPM_DATA (never inside this repository).
Usage: python scripts/create_owner_project.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # run as a plain script

from sqlalchemy.orm import Session

from app.config import load_settings
from app.services import projects as P
from app.services import registers as R

NAME = "Personal PM build"


def ensure_owner_project(session: Session) -> tuple[str, bool]:
    """Returns (business_id, created)."""
    existing = P.find_by_business_id(session, "PER-001")
    if existing is not None:
        return existing.business_id, False
    if P.list_projects(session, track="Personal", include_archived=True):
        raise RuntimeError("PER-001 is missing but other personal projects exist; "
                           "create the project by hand")
    project = P.create_project(
        session, name=NAME, status="Active", category="software", priority="High",
        goal="Build Personal PM, a local-first project management system, with Claude Code.",
        definition_of_done="Phase 1 (v0.1) used daily for one week; SRS acceptance tests pass.",
        next_action="Use v0.1 for a week and report issues.",
    )
    tool = R.get_or_create_tool(session, "Claude Code")
    R.set_project_tool(session, project.id, tool.id, "builds Personal PM")
    R.create_link(session, project.id, "folder", "Personal PM repository folder", "Source code")
    return project.business_id, True


def main() -> int:
    from app.database.connection import make_engine, make_session_factory, sqlite_url
    from app.integrations.backup import upgrade_database
    settings = load_settings()
    url = sqlite_url(settings.database_path)
    upgrade_database(settings)
    engine = make_engine(url)
    try:
        with make_session_factory(engine)() as session:
            business_id, created = ensure_owner_project(session)
            session.commit()
    finally:
        engine.dispose()
    verb = "Created" if created else "Already exists:"
    print(f"{verb} {business_id} {NAME} in {settings.data_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
