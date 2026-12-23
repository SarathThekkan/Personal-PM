# Progress

| Date | Task | Result | Follow-ups |
|---|---|---|---|
| 2026-12-14 | Fork | Created from EPMCS v0.4: removed the AI, Records and System pages from the sidebar, old specs and git history.  | Start P01 in `docs/plans/PERSONAL_PLAN.md` |
| 2026-12-14 | P01, P03, P07 | Engineering removed (pages, services, calculations, tests; domain trimmed to the Personal track). Renamed to Personal PM. 275 tests pass, ruff clean. | P02 (AI update and spend code), P04 dashboards, P05 sticky note |
| 2026-12-14 | P02 | Removed the AI-update inbox, prompt library service, AI spend code, schemas and sample data (tables kept). 217 tests pass, ruff clean. | USER_MANUAL still describes removed features (P09). |
| 2026-12-14 | P04 | Portfolio and cockpit now show progress, milestones, action flow, due lists, activity and notes; AI-session, AI-tool and spend views removed from both. Checked in a browser with demo data. | Weekly review cleaned up after Q-002. |
| 2026-12-14 | P05 | Sticky note per project on the cockpit (table `project_notes`, migration 0021, autosave; not exported or audited). 224 tests pass, ruff clean; checked in a browser, including the pre-migration backup. | Opening `/cockpit` directly on a fresh server shows Streamlit's default page list; a sidebar click made while the note is unsaved only saves it (click again to navigate). P06 next. |
| 2026-12-14 | Q-002 | Removed AI sessions and time from the weekly review and its export, and the tool renewal alert (data and tables kept). | |
| 2026-12-14 | P06 | Settings → Export and backup: Excel/CSV export (sticky notes opt-in), backup, confirmed restore. Fixed: restore failed on Windows and simultaneous first page loads broke the upgrade (engine race and pooled connections). 232 tests pass; restore checked in a browser with demo data. | Q-003, Q-004. P07 leftovers next. |
| 2026-12-14 | Q-003 | The app now listens on this computer only (checked: 127.0.0.1). | |
| 2026-12-14 | Q-004 | Added a decision and lesson form to the cockpit's Notes card; same-day notes show newest first. 236 tests pass; checked in a browser with demo data. | P07 leftovers, P09, P10. |
| 2026-12-14 | P07, P09 | New logo initial and package description; new SPEC.md; user manual, owner guide and README rewritten to match the app. | P10. |
| 2026-12-14 | P10a | Removed leftover AI-session, link and output items from Projects, Weekly review, Alerts, Export, Action board and Milestones. Tables and data are kept. | P10. |
| 2026-12-14 | P10 | All pages opened in a browser with demo data; tagged v0.1.0. | Q-005 visual sign-off. P08 optional. |
| 2026-12-14 | P11 | Added /pm-update: skill, inbox import at start and on request. 247 tests pass. | Q-005 visual sign-off. |
| 2026-12-23 | P11 | The project moved to a new folder. /pm-update no longer creates a missing inbox: it reports it, so updates cannot pile up unseen in an old location. 247 tests pass. | Q-005 visual sign-off. |
| 2026-12-23 | P12 | Fixed the sidebar project picker, which lost every second choice. Clicking a project on the Projects page opens its cockpit. 252 tests pass. | Owner decision on the cockpit chart changes. |
| 2026-12-23 | P13 | Clearer cockpit; imported actions keep the date of their file; direct links show the menu (`app/pages` is now `app/views`). 263 tests pass. | Q-005 visual sign-off. |
