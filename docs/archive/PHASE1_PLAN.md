# Phase 1 plan — Personal Tracker (v0.1.0)

Source: SRS Section 14.1. Goal: a local app the owner uses daily for
personal hobby and AI projects, updated mostly by `/epmcs-update`.

Status keys: `[ ]` to do, `[x]` done, `[!]` blocked (see OWNER_QUESTIONS).
Every task is done only when its tests pass, `ruff check .` is clean,
PROGRESS.md is updated, and a local commit `T<nn>: ...` exists.

## Week 1 — Foundation

- [x] **T01 Repository bootstrap.** `pyproject.toml` (Python >= 3.12;
  deps: streamlit, sqlalchemy, alembic, pandas, openpyxl, jsonschema;
  dev: pytest, ruff), `requirements.txt`, `README.md` (what, install,
  run), `LICENSE` (MIT unless the owner says otherwise), app skeleton
  per SRS Section 15, `scripts/check_public_safety.py` (fails on
  tracked `*.sqlite`/`*.db`, `EPMCS_DATA/`, `.env`, `.epmcs.json`,
  `config.local.toml`, and strings that look like keys/tokens),
  GitHub Actions CI running ruff + pytest on push (look up current
  action versions), one smoke test. `git init` with branch `main`.
  *Done when:* `pytest -q`, `ruff check .`, and the safety script pass.
- [x] **T02 Configuration and data folders.** `app/config.py`: data
  folder from `EPMCS_DATA_DIR`, else `config.local.toml`, else
  `../EPMCS_DATA`; creates `database/`, `projects/`, `inbox/processed/`,
  `inbox/rejected/`, `backups/`, `exports/`. *Tests:* resolution order,
  folder creation in a temp dir.
- [x] **T03 Database layer.** Engine/session factory, SQLite foreign
  keys on, declarative Base, common-fields mixin (SRS 6.3), Alembic
  set up for the app models. *Tests:* FK enforced, timestamps set.
- [x] **T04 Core models.** `projects` (business ID, track Engineering/
  Personal, data classification, name, goal, definition_of_done,
  category, priority, status, next_action, start/target dates,
  archived_at), `project_settings` (enabled modules), `audit_logs`.
  Migration. *Reqs:* PRJ-001..004, PRJ-010, PAI-001..004, PAI-017.
- [x] **T05 Personal models.** `actions` (board status, owner, due date,
  priority, closure evidence), `decisions` (ai_input flag), `lessons_learned`,
  `ai_tools`, `project_ai_tools`, `ai_sessions`, `external_links`,
  `ai_outputs`, `ai_update_imports`, `ai_update_review_items`; source/
  update_id fields per PAI-029. No secret fields (PAI-018). Migration.
- [x] **T06 Repositories and services.** CRUD with validation, business
  IDs (`PER-001`, `ACT-0001`, ...), archive instead of delete, audit log
  on status/date changes. *Tests:* ID uniqueness per project, archive,
  audit entries, project filtering (PRJ-009).
- [x] **T07 Streamlit shell.** `app/main.py`, sidebar navigation for
  Phase 1 pages only, project selector, `run_epmcs.bat` for Windows.
  *Tests:* Streamlit `AppTest` smoke test of each page.

## Week 2 — Personal registers

- [x] **T08 Projects page.** Create/edit/archive/reopen; track and
  classification; status; next action. *AT-017* (only selected modules
  shown).
- [x] **T09 AI tools.** Tool register (PAI-005) and tools per project
  (PAI-006).
- [x] **T10 AI session log.** Full form and quick capture with only
  date, project, tool, summary (PAI-007, PAI-008). *AT-018.*
- [x] **T11 Links and outputs.** External links (PAI-009); outputs with
  verification status (PAI-013).
- [x] **T12 Action board.** Columns Backlog/Next/In progress/Blocked/
  Done; overdue detection (PAI-011, COMMS-004, COMMS-007). *AT-009.*
- [x] **T13 Decisions and lessons.** Decision register with AI-input
  flag (COMMS-005, PAI-014); lessons, searchable (PAI-019).
- [x] **T14 Activity and health service.** Last activity and stale
  rule per SRS 5.9 in `app/calculations`; closure requires definition
  of done (PAI-020). *AT-019, AT-022.*

## Week 3 — Automation and safety

- [x] **T15 AI update format.** `docs/AI_UPDATE_FORMAT.md` and
  `schemas/epmcs-ai-update-1.schema.json` matching
  `.claude/skills/epmcs-update/SKILL.md` and SRS 9.5; example file in
  `sample_data/`.
- [x] **T16 Inbox importer.** Validate, idempotent by update_id,
  auto-apply per type, review queue for status/closures/Accepted,
  hold unknown projects, secret detection, null never overwrites,
  move to processed/rejected with error report (PAI-024..031).
  Runs on start-up and on demand. *AT-023, AT-024, AT-025.*
- [x] **T17 Review queue and portfolio board.** Review page (approve/
  reject items); home page portfolio board per SRS 7.6 (basic) with
  stale flags and quick capture (PAI-021).
- [x] **T18 Export, backup, restore.** Register export to CSV/XLSX
  (IMP-004); manual backup of database + project folders to a zip in
  `backups/`, restore with confirmation (BAK-001, BAK-003..005).
  No API key/token fields anywhere (*AT-021*). *AT-011, AT-012.*
- [x] **T19 Acceptance and release.** `tests/acceptance/` covering
  AT-009, AT-011, AT-012, AT-014 (no network needed), AT-017..019,
  AT-021..025; synthetic demo data script; `docs/USER_MANUAL.md`
  (Phase 1); `docs/releases/v0.1.0.md`; tag `v0.1.0`; create the
  owner's real project PER-001 "EPMCS build" in the real data folder
  (not in the repo) via a script the owner can re-run.

After T19: owner uses v0.1 for a week (SRS 14.1 completion list) and
reports issues in `docs/OWNER_QUESTIONS.md` or GitHub issues. Claude
Code continues with Phase 2 in parallel (`/epmcs-next` step 6).
