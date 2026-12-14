import json
from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from app.database.connection import Base, make_engine, sqlite_url
from app.database.migrate import alembic_config, upgrade_to_head


def test_migrations_match_models(tmp_path: Path):
    url = sqlite_url(tmp_path / "m.sqlite")
    upgrade_to_head(url)
    engine = make_engine(url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == [], f"models differ from migrations: {diff}"
    assert "projects" in inspect(engine).get_table_names()
    engine.dispose()


def test_upgrade_is_repeatable(tmp_path: Path):
    url = sqlite_url(tmp_path / "m.sqlite")
    upgrade_to_head(url)
    upgrade_to_head(url)


def test_existing_personal_projects_get_the_milestones_module(tmp_path: Path):
    url = f"sqlite:///{(tmp_path / 'old.sqlite').as_posix()}"
    command.upgrade(alembic_config(url), "0018")
    engine = sa.create_engine(url)
    with engine.begin() as c:
        for i, track in ((1, "Personal"), (2, "Engineering")):
            c.execute(sa.text(
                "INSERT INTO projects (id, business_id, track, data_classification, name, priority,"
                " status, created_at, updated_at) VALUES (:i, :b, :t, 'Personal',"
                " 'p', 'Medium', 'Idea', '2026-01-01', '2026-01-01')"),
                {"i": i, "b": f"X-{i}", "t": track})
            c.execute(sa.text(
                "INSERT INTO project_settings (project_id, enabled_modules, created_at, updated_at)"
                " VALUES (:i, '[\"actions\"]', '2026-01-01', '2026-01-01')"), {"i": i})
    upgrade_to_head(url)
    with engine.connect() as c:
        got = [json.loads(r[0]) for r in c.execute(sa.text(
            "SELECT enabled_modules FROM project_settings ORDER BY project_id"))]
    engine.dispose()
    assert got == [["actions", "milestones"], ["actions"]]
