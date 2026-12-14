# UI plan — dashboard redesign (U01–U10)

Source: `docs/design/UI_DESIGN_SPEC.md` and `docs/design/mockups/`.
Inserted by the owner on 2026-12-09. Do this plan **after finishing the
Phase 2 task in progress and before the next one**, then resume Phase 2.
Same rules as other plans (tests first, ruff, PROGRESS.md, local commit
`U<nn>: ...`, two sync windows). UI choices within the spec are yours;
record them in DECISIONS.md.

- [x] **U01 Theme and tokens.** `.streamlit/config.toml` theme and
  `[theme.sidebar]` from spec 2.1–2.3 (check the installed Streamlit
  version's supported keys); `app/ui/tokens.py`; bundled Inter + OFL
  licence; add `plotly` to dependencies (SRS 17 already names Plotly).
  *Done when:* app starts offline with the new theme; token tests.
- [x] **U02 Components.** `app/ui/components.py` and `app/ui/style.css`
  per spec 4; status→style map covers every status in `app/domain.py`.
  *Tests:* unknown renders `–`; text is HTML-escaped; every domain
  status has a style.
- [x] **U03 Charts.** `app/ui/charts.py` with the `epmcs` Plotly template
  and the functions in spec 5. *Tests:* series order and colours,
  budget bar turns red over budget, empty input gives empty state.
- [x] **U04 Navigation shell.** Sections, Material icons, logo, sidebar
  styling per spec 6; keep module visibility rules (`utils/navigation.py`).
- [x] **U05 Dashboard services.** Aggregates for the Portfolio and
  Project cockpit pages (sessions per week by tool, status counts,
  action flow, done per day, burn-up, monthly spend vs budget, due soon
  and overdue, outputs by verification, time logged with unknown
  count). *Tests:* known cases, unknown ≠ 0, archived excluded.
- [x] **U06 Portfolio page** per mockup `Portfolio.dc.html`.
- [x] **U07 Project cockpit page** (new) per mockup `ProjectCockpit.dc.html`.
- [x] **U08 Action board** per mockup `ActionBoard.dc.html` (keep move,
  add, audit behaviour; AT-009 still passes).
- [x] **U09 Remaining pages.** Apply header, KPI strip, and table
  conventions to every other page; charts on AI spend and Weekly review.
- [x] **U10 Visual check and docs.** Run the app with demo data and check
  each page against its mockup (Playwright screenshots if available,
  otherwise a manual checklist in PROGRESS.md); update USER_MANUAL;
  add the engineering mockups (Executive, Schedule, Documents) as the
  UI target in the Phase 3+ plans when those are written; add a
  non-blocking owner question asking for visual sign-off.
