# Phase 4 plan — Procurement (v0.4.0)

Source: SRS Sections 4.6 (PRC-001..009), 14 (roadmap), 6 alerts ("Vendor delivery forecast exceeds
required date"). Goal: vendors, procurement packages with stage tracking, PO value and dates,
vendor document submissions, deliveries, and links to WBS, schedule and deliverables.
Rules as in Phase 3: tests first, `pytest -q` and `ruff check .` clean, PROGRESS.md, local
commits `T<nn>: ...`, additive migrations (bump `tests/test_safe_migrations.py` down_revision),
new decisions in DECISIONS.md, Personal track independent of engineering modules, UI built with
`app/ui` and added to the Engineering section of `app/ui/shell.py`. New module name
`procurement` goes in `domain.ENGINEERING_MODULES` and `RELEASED_MODULES`.

- [x] **T50 Vendor register** (PRC-001, PRC-009). Vendors with contact, category, status and
  performance notes; archive not delete; Vendors page.
- [x] **T51 Procurement packages** (PRC-002, PRC-008). Packages with business ID, scope, owner,
  links to WBS element, schedule activity and deliverables.
- [x] **T52 Package stages** (PRC-003). Fixed ordered stages (RFQ, quotation, TBE, CBE, PO,
  manufacturing, inspection, delivery) with dates per stage and an audited stage history.
- [x] **T53 Purchase orders** (PRC-004). PO number, vendor, value, currency (project currency),
  issue date; unknown value stays None.
- [x] **T54 Delivery dates and alerts** (PRC-006, PRC-007). Required, forecast and actual
  delivery per package; forecast-late and overdue flags; alerts through `services/alerts.py`.
- [x] **T55 Vendor documents** (PRC-005). Vendor document submissions and reviews linked to
  the package and, where relevant, the document register.
- [x] **T56 Procurement dashboard and schedule link.** KPIs and chart on the Procurement page;
  delivery dates shown against the schedule activity; procurement register export and import
  template through the import framework.
- [x] **T57 Acceptance and release.** Acceptance tests (delivery forecast-late and overdue,
  AT-009 deliverables/deliveries), release notes v0.4.0, USER_MANUAL, local tag, write
  `PHASE5_PLAN.md`.
