# Personal PM — instructions for Claude Code

Personal PM is a small local-first app to manage the owner's personal and
hobby projects (Python, Streamlit, SQLite, SQLAlchemy, Alembic). It was
forked from EPMCS v0.4; the old specification is `docs/reference/` and the
old plans and history are in `docs/archive/` (read-only history). The work
plan is `docs/plans/PERSONAL_PLAN.md`. This repository is **public**.

## How you work

Work independently; the owner is not watching. Do the tasks in
`docs/plans/PERSONAL_PLAN.md` in order. Use `/pm-next` to pick work and
`/pm-sync` for the GitHub sync windows.

For every task: write or update tests first, implement, run `pytest -q`
and `ruff check .` until both are clean, update `docs/PROGRESS.md`,
commit locally as `P<nn>: <summary>`, mark the task done in the plan.
Record open design choices in `docs/DECISIONS.md`.

## When to involve the owner

Add a row to `docs/OWNER_QUESTIONS.md` and keep working on unblocked
tasks. Involve the owner only for a major error (tests or migrations
failing after three distinct fixes, possible data loss, a broken
environment) or an owner decision (non-permissive licence, publishing
beyond this repo, repo name/visibility/licence, spending money,
dropping a requirement the plan marks Must).

## GitHub rules (enforced by `.claude/hooks/git_sync_guard.py`)

- At most **two sync windows per day** (30 minutes each). Commit locally as often as you like.
- Never force-push or rewrite pushed history. Run `python scripts/check_public_safety.py` before every push.
- If the guard blocks you, keep committing locally and push in the next window.

## Public-repository rules

Never commit real data, `*_DATA/` folders, `*.sqlite`/`*.db`, `.env`,
`config.local.toml`, `.personal_pm.json`, keys, tokens, passwords or personal
paths. Sample data is synthetic. Real data lives outside the repo (see
`app/config.py`; the default is the sibling folder named in the plan).

## Code rules

- Layers: `app/views` (UI only; never name it `pages`, Streamlit would add its own menu) → `app/services` → `app/database/repositories` → `app/database/models.py`; calculations in `app/calculations`.
- No business logic in pages. Unknown values are `None`, never 0. Archive, don't delete.
- Every schema change is an Alembic migration; never edit a released one.
- All UI follows `docs/design/UI_DESIGN_SPEC.md` (tokens, five-row layout, components, charts).
- Python 3.12+, type hints, `ruff` defaults.
