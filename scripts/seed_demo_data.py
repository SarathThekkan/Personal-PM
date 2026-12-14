"""Fill a database with synthetic demo data (safe to commit; nothing here is real).

Usage: python scripts/seed_demo_data.py --data-dir <folder>
The folder must be a scratch location. The script refuses to touch a database that already
contains projects, so it can never mix demo data into real data.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # run as a plain script

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import ensure_data_folders
from app.services import projects as P
from app.services import registers as R


def seed(session: Session, today: date | None = None) -> list[str]:
    """Create demo projects and records. Returns the business IDs created."""
    today = today or date.today()
    if P.list_projects(session, include_archived=True):
        raise RuntimeError("database already contains projects; refusing to add demo data")
    claude = R.create_tool(session, "Demo Chat Assistant", vendor="Demo Vendor",
                           tool_type="chat assistant", plan_tier="Pro", monthly_cost=20.0)
    agent = R.create_tool(session, "Demo Coding Agent", vendor="Demo Vendor",
                          tool_type="coding agent", monthly_cost=100.0)
    specs = [
        ("Garden irrigation controller", "Active", "hobby", "Automate watering from soil data.",
         3, "Calibrate the moisture sensor"),
        ("Recipe organiser", "Active", "software", "Searchable recipe collection.",
         30, "Import the first 20 recipes"),
        ("Photo archive cleanup", "Paused", "admin", "Deduplicate family photos.", 60, None),
        ("Learn embeddings", "Idea", "learning", "Understand vector search basics.", None, None),
    ]
    ids = []
    for name, status, category, goal, last_days, next_action in specs:
        p = P.create_project(session, name=name, status=status, category=category, goal=goal,
                             next_action=next_action,
                             definition_of_done="Works for a month without attention")
        ids.append(p.business_id)
        if last_days is not None:
            when = today - timedelta(days=last_days)
            R.create_session(session, p.id, when, claude.id, f"Planned work on {name}.",
                             duration_minutes=45)
            R.create_session(session, p.id, when, agent.id, f"Built a prototype of {name}.")
            R.set_project_tool(session, p.id, agent.id, "writes code")
        R.create_action(session, p.id, "Write the README", board_status="Next",
                        due_date=today - timedelta(days=2) if last_days == 30 else None)
        R.create_action(session, p.id, "Choose a name", board_status="Done")
        R.create_decision(session, p.id, "Keep everything local", ai_input=True,
                          rationale="No cloud dependency needed")
        R.create_lesson(session, p.id, "Small steps with tests work best", category="process")
        R.create_link(session, p.id, "folder", f"C:/demo/{p.business_id}", "Working folder")
        R.create_output(session, p.id, "Prototype", output_type="code",
                        verification_status="Not reviewed")
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, help="scratch data folder (never real data)")
    args = parser.parse_args(argv)
    from app.database.connection import make_engine, make_session_factory, sqlite_url
    from app.integrations.backup import upgrade_database
    settings = ensure_data_folders(Path(args.data_dir))
    url = sqlite_url(settings.database_path)
    upgrade_database(settings)
    engine = make_engine(url)
    try:
        with make_session_factory(engine)() as session:
            ids = seed(session)
            session.commit()
    except RuntimeError as exc:
        print(f"Not seeded: {exc}")
        return 1
    finally:
        engine.dispose()
    print(f"Created demo projects {', '.join(ids)} in {settings.data_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
