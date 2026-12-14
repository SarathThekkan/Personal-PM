# Phase 3 plan — Planning and engineering (v0.3.0)

Source: SRS Sections 4.3, 4.4, 14 (roadmap), OD-003. Goal: activities, baseline, Gantt, CPM,
engineering deliverables register and weighted progress. UI target: `docs/design/mockups/`
(Schedule, Documents, Executive) per `docs/design/UI_DESIGN_SPEC.md`.
Rules as in Phase 2: tests first, ruff, PROGRESS.md, local commits `T<nn>: ...`, additive
migrations, Personal track independent of engineering modules.

- [x] **T40 Activities.** Activities linked to WBS elements with dates, duration in working
  days (use `calculations/calendar.py`), owner, status (SCH requirements, WBS-004).
- [x] **T41 Dependencies.** FS/SS/FF/SF with lag; cycle and invalid-date detection.
- [x] **T42 CPM.** Forward/backward pass, float, critical path in `app/calculations/`; known
  test case.
- [x] **T43 Baseline.** Save and compare baselines; variance per activity.
- [x] **T44 Gantt and schedule page.** Plotly Gantt per mockup `Schedule.dc.html`.
- [x] **T45 Deliverables register (EDR).** Deliverables linked to documents, WBS, discipline,
  planned and actual submission dates, internal/client review status, client comments
  (ENG-001..003, 005, 006, 009, 010, 012).
- [x] **T46 Progress.** Configurable stage weights, manually approved weights (OD-003),
  weighted progress per deliverable, WBS and discipline (ENG-011). *AT-004.*
- [x] **T47 Overdue submissions and reviews.** Alerts and report (ENG-012).
- [x] **T48 WBS import/export** through the import framework (WBS-005).
- [x] **T49 Acceptance and release.** Acceptance tests for new ATs, release notes v0.3.0,
  tag, write `PHASE4_PLAN.md`.

## UI target

Build each new page with the UI kit (`app/ui`) and match its mockup in `docs/design/mockups/`: Schedule.dc.html for activities, Gantt and resources (T40-T47); Documents.dc.html for document progress and the deliverables register (T48); Executive.dc.html is the target for the v0.5-v0.7 dashboards. New aggregates go in `app/services/dashboard.py` with tests on known, unknown and empty data.
