# Personal PM specification

## Purpose

A small app to manage one person's personal and hobby projects. It runs on your own computer,
works offline and keeps its data in a folder outside the repository. It is served to this
computer only.

## Pages

| Section | Page | What it does |
|---|---|---|
| Overview | Portfolio | Figures, progress, action flow, upcoming milestones, due and overdue actions, recent notes, project table |
| Overview | Alerts | Breaches (true now) and warnings (coming up) |
| Overview | Weekly review | What was active, stale, decided and learned in a period; Excel download |
| Work | Projects | Create, edit, archive and reopen |
| Work | Project cockpit | One project: progress, milestones, actions, decisions and lessons, sticky note |
| Work | Action board | Backlog, Next, In progress, Blocked, Done |
| Work | Milestones | Name, status, start and target dates |
| Settings | Export and backup | Excel or CSV export, backup, restore |

## Data

SQLite database, with every schema change made by an Alembic migration (a backup is taken
first). Main records: projects, actions, milestones, decisions, lessons and project notes.
Records are archived, not deleted. An unknown value stays empty; it is never shown as zero.

Some tables inherited from the parent app (AI tools and sessions, links, outputs, engineering)
are still in the schema but have no page.

## Updates from Claude

The `/pm-update` skill writes one JSON file (`pm-update/1`, see the skill) into `inbox/`. A file
is applied completely or rejected, then moved to `inbox/processed/` or `inbox/rejected/`.

## Sticky note

One note per project (`project_notes`: project, text, updated time). The yellow **Note** button
at the bottom right of the cockpit opens it. It saves when you leave the box and shows "Saved".
Note text is never logged, and is exported only when you tick the box. A backup holds the whole
database, so it includes notes.

## Look

`docs/design/UI_DESIGN_SPEC.md`: colour tokens, five-row dashboard layout, offline font and charts.

## Not included

Engineering features, AI-tool registers, accounts, sync and access from other devices.
