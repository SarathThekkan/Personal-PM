# Personal PM — work plan (P01–P10)

Goal: a simple local app to manage personal and hobby projects. Same look
as the current app (`docs/design/UI_DESIGN_SPEC.md`). Engineering features
and AI-tool registers are not wanted. Mark tasks `[x]` when done.

Starting point: forked from EPMCS v0.4. Already done: the AI, Records, System and
Engineering pages and the engineering code were deleted; the sidebar shows
Overview and Work. `sample_data/` and the AI-update tests were removed in P02.

- [x] **P01 Green baseline.** (done 2026-12-14: 275 tests, ruff clean on Python 3.12) Python 3.12 env, `pip install -r requirements.txt`, run `pytest -q` and `ruff check .`. Fix what the removal broke (for example `tests/test_pages_registers.py` and `tests/test_pages_review_home.py` still target deleted pages; delete or trim those tests, never the tests of kept pages). Remove `pending update` notices (`app/utils/notices.py`) if they point to removed pages.
- [x] **P02 Remove the AI-update and spend code.** Delete `services/update_import.py`, `services/prompts.py`, `services/spend.py`, `calculations/spend.py`, `integrations/inbox.py`, `update_schema.py`, `schemas/`, and their tests. Remove the spend and update-import use in `services/alerts.py`, `dashboard.py`, `portfolio.py`, `weekly_review.py`. Keep the database tables and models for now (no destructive migration yet).
- [x] **P03 Engineering section removed** (owner answered Q-001: remove; done 2026-12-14). Database tables for engineering still exist; P08 drops them. Delete the Engineering pages, services, calculations, tests and the module-visibility code in `app/utils/navigation.py`; the Engineering nav section goes.
- [x] **P04 Rework dashboards.** Portfolio and Project cockpit show: progress and milestones, action flow, overdue and due soon, activity, and notes. Replace AI-session and AI-spend charts. Keep the five-row layout and tokens.
- [x] **P05 Sticky note** (tests first). Table `project_notes` (project, text, updated time) with an Alembic migration, `services/notes.py`, and a floating note on every Project cockpit page: a yellow button fixed at the bottom right (`position: fixed` on a keyed container; verify the Streamlit version supports keys with Context7) that expands to a text box, autosaves on change, shows "Saved", and reloads the text when the project changes. Notes are per project. Never shown in the logs or exports unless the owner enables export.
- [x] **P06 Backup.** A small Settings area (sidebar footer or page) with Export and Backup, keeping the existing automatic backup before migrations.
- [x] **P07 Rename** (mostly done 2026-12-14: names, env var `PERSONAL_PM_DATA_DIR`, data folder `../PersonalPM_DATA`, skills `/pm-next` and `/pm-sync`, CSS prefix `pm-`). Titles and theme checked 2026-12-14. App title, page titles, `run_personal_pm.bat` to `run_personal_pm.bat`, README, package name, the data folder (default sibling `PersonalPM_DATA`, env `PERSONAL_PM_DATA_DIR`), `.gitignore`, `scripts/check_public_safety.py` patterns, and the sync-guard text. Rename skills `/pm-next` and `/pm-sync` to `/pm-next` and `/pm-sync`.
- [ ] **P08 Migrations.** Optional: squash migrations into one fresh baseline once the schema is final and no data needs to survive. Skip if the owner copied real data.
- [x] **P09 Docs.** A one-page `docs/SPEC.md` (purpose, pages, data, sticky note), a short user manual, and update `docs/OWNER_GUIDE.md`.
- [x] **P10 Verify and release.** All tests and ruff clean, click through every page, `python scripts/check_public_safety.py`, tag `v0.1.0`, add a non-blocking owner question for visual sign-off.

Done when: the sidebar shows only Overview and Work (plus Settings), every cockpit has a working sticky note, and the suite is green.

- [x] **P11 Session updates** (owner request 2026-12-14). `/pm-update` skill and inbox import.
- [x] **P12 Picker and project links** (owner request 2026-12-23). The sidebar picker keeps every choice; clicking a project on the Projects page opens its cockpit.
- [x] **P13 Clearer cockpit** (owner request 2026-12-23). Next five milestones, attention list beside them, status bars, no daily chart; imported actions keep the date of their file; direct links always show the menu.
