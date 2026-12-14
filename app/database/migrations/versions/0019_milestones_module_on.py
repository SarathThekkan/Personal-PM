"""switch the milestones module on for existing personal projects (D-073)

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-11
"""
import json

import sqlalchemy as sa
from alembic import op

revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    rows = bind.execute(sa.text(
        "SELECT s.id, s.enabled_modules FROM project_settings s "
        "JOIN projects p ON p.id = s.project_id WHERE p.track = 'Personal'")).all()
    for row_id, raw in rows:
        modules = json.loads(raw)
        if "milestones" not in modules:
            bind.execute(sa.text("UPDATE project_settings SET enabled_modules = :m WHERE id = :i"),
                         {"m": json.dumps([*modules, "milestones"]), "i": row_id})


def downgrade() -> None:
    pass  # which projects had it off before is not recorded; an enabled module loses nothing
