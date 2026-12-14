# Phase 5 plan — Cost and project controls (v0.5.0)

Source: SRS Sections 4.7 (CST-001..012), 4.13 (RSK-001..008), 4.14 (CHG-001..006), 14 roadmap,
OD-001 (currency), AT-007 (CPI/SPI), AT-008 (risk heat map). Goal: budget, commitments, actual
cost, EAC, EVM, risk and issue register, change management.
Rules as in Phase 4: tests first, `pytest -q` and `ruff check .` clean, PROGRESS.md, local
commits `T<nn>: ...`, additive migrations (bump `tests/test_safe_migrations.py` down_revision),
decisions in DECISIONS.md, unknown is None never 0, UI from `app/ui`. New modules `cost`, `risk`,
`change` go in `domain.ENGINEERING_MODULES` and `RELEASED_MODULES`.

- [ ] **T58 Budget** (CST-001..003, CST-007). Original approved budget, approved budget changes
  held separately, current approved budget; lines by WBS element and cost code.
- [ ] **T59 Actual cost and commitments** (CST-004, CST-005, CST-011). Cost transactions;
  commitments from purchase orders kept separate from actuals; the same cost cannot be both a
  commitment and an actual (a PO line moves from commitment to actual, never counted twice).
- [ ] **T60 Forecast and EAC** (CST-006, CST-012). Forecast to complete, EAC, variance; currency
  and exchange-rate assumptions stored with each report.
- [ ] **T61 Earned value** (CST-010, AT-007). PV, EV, AC, CV, SV, CPI, SPI from schedule progress
  and cost where inputs exist (else None); known test case.
- [ ] **T62 Cash flow** (CST-008). Monthly cash-flow forecast from budget and PO dates.
- [ ] **T63 Risk register** (RSK-001..005, AT-008). Probability and impact, score, owner, status,
  mitigation, heat map from stored values.
- [ ] **T64 Issues** (RSK-006..008). Issues linked to risks, WBS and actions; overdue alerts.
- [ ] **T65 Change management** (CHG-001..006). Change requests with cost and schedule impact,
  approval, approved changes feeding the current budget (CST-002, CST-009).
- [ ] **T66 Cost, risk and change pages and dashboards.** KPI strips and charts; exports and
  import templates.
- [ ] **T67 Acceptance and release.** AT-007, AT-008 and chain tests, release notes v0.5.0,
  USER_MANUAL, local tag, write `PHASE6_PLAN.md`.
