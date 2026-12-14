# Phase 2 plan — Personal Plus and engineering foundation (v0.2.0)

Source: SRS Sections 2.3, 14 (roadmap, 14.2, 14.3), 4.1, 4.2, 4.5, 4.17, 4.19, 5.9, 10, 12.5.
Goal: finish the personal track (spend, prompt library, milestones, weekly review, alerts,
automatic backup) and lay the engineering foundation on the same database.

Status keys: `[ ]` to do, `[x]` done, `[!]` blocked. A task is done only when its tests pass,
`ruff check .` is clean, PROGRESS.md is updated and a local commit `T<nn>: ...` exists.
Upgrade rules (SRS 14.3) apply to every task: additive Alembic migrations, no restructuring
of Phase 1 tables, Personal track must not depend on engineering modules.

## Week 4 — Safe upgrades and personal plus

- [x] **T20 Safe migrations.** Automatic backup before applying any pending migration; stop
  with a clear message if the migration fails (14.3 #3). Test: upgrade a copy of a v0.1.0
  database (fixture built from the 0002 schema with data) without data loss (14.3 #4).
  *Reqs:* BAK-002 (part), BAK-005.
- [x] **T21 AI spend.** Usage-based costs per project per month, subscription allocation
  by percentage, unallocated subscription cost at portfolio level, optional monthly budgets
  (PAI-015, PAI-016; SRS 5.9; OD-013). Calculation in `app/calculations/spend.py`.
  *AT-020* against a known test case. Add month-to-date spend to the portfolio board.
- [x] **T22 Prompt and context library.** Prompts, system instructions, CLAUDE.md files,
  skills, agent configurations with version, tags, linked projects, effectiveness notes
  (PAI-010). Searchable.
- [x] **T23 Milestones.** Lightweight milestones per personal project without a schedule
  baseline (PAI-012); import `milestones` and `spend` sections of update files (note: update
  format stays backward compatible, SRS 14.3 #7).
- [x] **T24 Weekly personal review.** Report content per SRS 12.5 as a page and an Excel
  export (active projects, stale, sessions by project and tool, time spent with incomplete
  data flagged, outputs and review status, decisions and lessons, month-to-date spend,
  planned focus).
- [x] **T25 In-app alerts.** Alert service and page for the personal conditions in SRS
  Section 10 (overdue action, stale project, Not-reviewed output beyond target, renewal
  approaching, spend over budget, inbox awaiting review or rejected, backup failure);
  configurable thresholds; warnings distinguished from breaches.
- [x] **T26 Automatic backup.** Configurable automatic backup (daily when data changed,
  retention count), run at start-up; backup failure raises an alert (BAK-002, OD-007).

## Week 5 — Engineering foundation

- [x] **T27 Engineering project setup.** Engineering-track creation with phases and
  disciplines, project settings, calendar defaults (PRJ-005..008, OD-001, OD-002), module
  navigation only for released and enabled modules (14.3 #5). *AT-001* (five independent
  projects).
- [x] **T28 WBS.** Hierarchical WBS per project with parent/child, codes, owners,
  archive; tree view (WBS-001..006). Tests for hierarchy integrity.
- [x] **T29 Document register and revisions.** Document register with numbering convention
  (SRS 11.1), revision history that never overwrites prior revisions, status workflow
  (DOC-001..010, OD-004, OD-006). *AT-003.*

## Week 6 — Import and release

- [x] **T30 Excel/CSV import framework.** Template-driven import with column and type
  validation, preview, error report, all-or-nothing commit (IMP-001..003, IMP-006);
  first template: engineering deliverables / documents; optional AI-session import
  template (PAI-022). *AT-002* (500 rows), *AT-016.*
- [x] **T31 Acceptance and release.** `tests/acceptance/` for new ATs (AT-001, AT-002,
  AT-003, AT-016, AT-020) plus re-run of all Phase 1 ATs; update USER_MANUAL;
  `docs/releases/v0.2.0.md`; tag `v0.2.0`; write `docs/plans/PHASE3_PLAN.md` from SRS 14
  (activities, baseline, Gantt, CPM, deliverables, progress).
