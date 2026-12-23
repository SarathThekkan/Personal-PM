# Personal PM UI design specification

Status: approved direction from the owner, 2026-12-09. Applies to every
page, current and future. Visual reference: the mockups in
`docs/design/mockups/` (open them as source; the data in them is
synthetic sample data). If this spec and a mockup disagree, this spec wins.

Goal: replace the plain Streamlit look with a dashboard UI that has
real charts and **the same colours, components, and layout order on
every page**.

## 1. Principles

1. One shell: navy sidebar, light grey ground, white cards.
2. One meaning per colour (Section 2.2). Status colours are never chart
   series colours, and series colours never mean status.
3. Five-row layout on every page (Section 3), same order.
4. Every number comes from a service function; pages only render.
5. Unknown values show `–`, never `0` (SRS 5.8). Charts with missing
   data show an empty state that says what is missing.
6. Works offline: no CDN, no Google Fonts at runtime (SRS 3.4, AT-014).

## 2. Tokens

Keep them in `app/ui/tokens.py` (single source) and mirror the Streamlit
ones in `.streamlit/config.toml`.

### 2.1 Surfaces and text

| Token | Value | Use |
|---|---|---|
| `NAVY` | `#0F2747` | sidebar background |
| `NAV_ACTIVE` | `#1D3D69` | active nav item, sidebar inputs |
| `NAV_TEXT` | `#C9D6EA` | sidebar text; section labels `#8FA3C0` |
| `GROUND` | `#F2F4F8` | page background |
| `CARD` | `#FFFFFF` | cards, border `#E3E8EF`, radius 12 px |
| `TEXT` | `#172033` | primary text |
| `TEXT_2` | `#5B6475` | labels, captions, axis text |
| `TRACK` | `#E8ECF2` | progress-bar background |
| `GRID` | `#EEF1F5` | chart gridlines, table row lines |
| `ACCENT` | `#2563EB` | primary button, links `#1D4ED8`, "actual" series |

### 2.2 Status (fixed meanings)

| Status | Solid | Chip bg / text | Means |
|---|---|---|---|
| Good | `#16A34A` | `#DCFCE7` / `#166534` | on track, done, accepted, IFC, CPI/SPI ≥ 1 |
| Warning | `#D97706` | `#FEF3C7` / `#92400E` | stale, in review, slipping, near budget |
| Breach | `#DC2626` | `#FEE2E2` / `#991B1B` | overdue, blocked, critical, over budget |
| Critical | `#DC2626` | `#DC2626` / `#FFFFFF` | risk score ≥ 20, critical register items |
| Info | `#2563EB` | `#DBEAFE` / `#1E40AF` | active, in progress, dates ahead |
| Neutral | `#94A3B8` | `#E2E8F0` / `#334155` | planned, paused, backlog, not started |
| AI | `#7C3AED` | `#EDE9FE` / `#5B21B6` | AI-informed, created by AI update |

Risk heat map: score ≤4 good, 5–9 warning, 10–16 breach-light
(`#FECACA`/`#991B1B`), ≥20 critical. Resource load: <60 % neutral
light `#F1F5F9`, 60–100 % good light, >100 % breach-light.

### 2.3 Chart series (always in this order)

`#2563EB` blue, `#0D9488` teal, `#7C3AED` violet, `#60A5FA` sky,
`#94A3B8` slate. Conventions: planned = slate, actual = blue,
forecast = blue dashed; today / cut-off / data date = red dashed
vertical line; plan or target on a bar = thin dark marker `#172033`.
Action board statuses: Backlog slate, Next sky, In progress blue,
Blocked red, Done green (same on the board and in charts).

### 2.4 Type

Inter (bundle it locally: `app/static/fonts/`, SIL OFL licence file
included; fall back to `system-ui, sans-serif` if loading fails).
Page title 26/700; KPI value 28/700 tabular numbers; card title
15/600; body and tables 13/400; labels and axis text 12/500 `TEXT_2`.
No emoji anywhere in the UI; page icons use Streamlit Material icons
(`:material/...:`), which ship with Streamlit.

## 3. Page layout (five rows)

```
Sidebar | 1 Header: title + context chips (cut-off, baseline, status) | filters + buttons (one primary, last)
        | 2 KPI strip: 4–6 tiles, equal width
        | 3 Primary chart (2/3, trend over time) | composition chart (1/3)
        | 4 Three panels: breakdown | matrix or targets | due and overdue
        | 5 Register table, full width
```

Streamlit mapping: row 2 `st.columns(n)`; row 3 `st.columns([2, 1])`;
row 4 `st.columns(3)`; cards `st.container(border=True)`; header
actions `st.container(horizontal=True, horizontal_alignment="right")`.
A page may drop rows it has no data for but never reorders them.
Register-only pages (prompts, links) use rows 1, 2 and 5.

## 4. Components (`app/ui/components.py`)

| Component | Spec |
|---|---|
| `page_header(title, subtitle, chips, actions)` | title 26/700; subtitle `TEXT_2`; chips after title |
| `kpi_strip(list[Kpi])` | tile: label, value, then ONE of: context line, chip, or progress bar with plan marker and delta (`−4.8 pts` in breach colour, `+` in good) |
| `status_chip(status)` | colours from 2.2 by a status → style map, never chosen per page |
| `progress_bar(actual, plan=None, target=None)` | 10 px bar on `TRACK`, marker for plan/target |
| `legend(items)` | 10 px squares or 14 px line samples, 12 px text |
| `card(title)` | context manager around `st.container(border=True)` + card title |
| `empty_state(message)` | for charts with no or partial data |
| register tables | `st.dataframe` with `column_config` (ProgressColumn, LinkColumn, chips as text with status colour via Styler where supported); IDs first; numbers right-aligned |

Inject `app/ui/style.css` once per run (via `st.html`) for the few
things the theme cannot do (KPI tile, chips, legend). Keep it under
150 lines; scope every class with an `pm-` prefix.

## 5. Charts (`app/ui/charts.py`, Plotly)

Register a Plotly template `personal_pm`: transparent paper and plot
background, Inter 12 px `TEXT_2`, gridlines `GRID`, no zero line,
legend top-right horizontal, margins 8/8/24/8, hover label white.
Render with `st.plotly_chart(fig, theme=None, width="stretch")` so the
template is used as is. Functions (each unit-tested for series order
and colours):

- `stacked_bars(periods, series)`: sessions per week by tool
- `donut(parts, centre_label)`: status or verification composition
- `burnup(done, scope)` and `sparkline(values)`
- `budget_bars(months, values, budget)`: bars over budget turn breach red
- `s_curve(periods, planned, actual, forecast, cutoff)`
- `period_and_cumulative(periods, planned_pct, actual_pct)`: bars + lines
- `evm_bars(pv, ev, ac)`
- `timeline(rows, today)`: milestones/Gantt via `px.timeline`, critical in red, remaining light
- risk heat map and resource-load table: HTML grids via components (not Plotly)

## 6. Navigation

`st.navigation` with sections in this order: Overview (Portfolio,
Alerts, Weekly review), Work (Project cockpit, Projects, Action board,
Milestones), AI (Sessions, Tools, Spend, Prompt library, Update inbox),
Records (Links and outputs, Decisions and lessons), Engineering (only
released and enabled modules), System (Import, Export and backup).
Sidebar theme from 2.1; `st.logo` with a small local SVG wordmark;
project selector and the alert summary stay in the sidebar.

## 7. Page specifications

| Page | Mockup | Rows |
|---|---|---|
| Portfolio (home) | `Portfolio.dc.html` | KPIs: active, on track %, stale, overdue actions, outputs to review, AI spend vs budget · sessions per week by tool (stacked) + projects by status (donut) · action flow + done per day, AI spend by month vs budget, due soon and overdue · active projects table |
| Project cockpit | (this row replaces `ProjectCockpit.dc.html`) | header with status chips and goal, next-action banner · KPIs: actions done %, milestones, open actions, overdue / due in 7 days, last activity · next five open milestones on a timeline with "Show all" (3/5) + overdue and due soon (2/5) · actions by status (bars) + done against scope with a one-line summary · decisions and lessons, entry form below |
| Action board | `ActionBoard.dc.html` | KPIs · five columns with coloured headers and counts; cards show ID, priority chip, title, project, due chip; overdue cards breach border; "Show N more" |
| AI spend | (pattern) | KPIs · spend by month vs budget + by tool donut · per project, subscriptions, budgets · usage cost register |
| Weekly review | (pattern) | KPIs · sessions by day/tool + time by project · outputs, decisions, lessons · focus list |
| Other register pages | (pattern) | header, KPI strip where meaningful, register table |
| Executive (v0.5–v0.7) | `Executive.dc.html` | progress vs plan, SPI, CPI, EAC, high risks, overdue · S-curve + EVM bars · area progress, risk heat map, milestones · management attention |
| Schedule (v0.3) | `Schedule.dc.html` | KPIs · Gantt with data-date line · resource allocation heat table + flags |
| Documents (v0.2/v0.3) | `Documents.dc.html` | KPIs · monthly + cumulative progress + discipline matrix · by purpose, review cycle time, overdue · deliverables register |

New aggregate service functions needed for these pages go in
`app/services/dashboard.py` (or the owning service) with tests on known
cases, including unknown and empty data.

## 8. Done when

- Every page uses the shell, header, and token colours; no hard-coded
  colours outside `app/ui/tokens.py`, `style.css`, and `config.toml`.
- Portfolio, Project cockpit, and Action board match their mockups in
  layout order, colours, and chart types.
- All existing tests and AppTest smoke tests pass; new component and
  chart tests pass; the app runs with the network off.
