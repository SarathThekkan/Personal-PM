# Personal PM user manual (Phase 1, v0.1)

Personal PM is a local app for tracking personal and AI-assisted projects. It runs on your
computer and needs no internet connection.

## Start

1. Install Python 3.12+ and run `python -m pip install -r requirements.txt` once.
2. Start the app: double-click `run_personal_pm.bat`, or run
   `python -m streamlit run app/main.py`. Your browser opens the app.

## Where your data lives

Your data is **not** in the repository. It is in the folder named by the `PERSONAL_PM_DATA_DIR`
environment variable, or `data_dir` in `config.local.toml`, or `../PersonalPM_DATA` next to the
repository. Inside: `database/`, `projects/`, `inbox/`, `backups/`, `exports/`.

Optional settings in `config.local.toml` (never committed):

```toml
data_dir = "D:/MyData/Personal PM"
stale_days = 14

[auto_apply]      # true = apply without review; false = ask first
sessions = true
links = true
lessons = true
actions = true
decisions = true
outputs = true
next_action = true
```

## Pages

- **Portfolio** (home): your personal projects grouped by status, with next action, last
  activity, tools, open and overdue actions, and a **Stale** flag for Active projects with
  no activity for 14 days. Filter by status, category, tool or data classification. The
  **quick capture** form logs an AI session in under a minute (project, tool, summary).
- **Projects**: create, edit, archive and reopen. Choose the track, data classification,
  and which modules the project uses. A project can be set to Completed only when a
  definition of done is recorded; outputs still "Not reviewed" are listed at closure.
- **Action board**: Backlog, Next, In progress, Blocked, Done. Overdue open actions are
  flagged. Archive instead of delete.
- **AI sessions**: date, tool and summary are enough; model, objective, minutes,
  follow-up and conversation reference are optional. An empty duration means unknown, not
  zero.
- **AI tools**: your tool register and the role of each tool per project. Never store API
  keys or tokens in Personal PM.
- **Links and outputs**: repositories, conversations, folders, deployments; and produced
  outputs with verification status (Not reviewed, Reviewed, Tested, Accepted).
- **Decisions and lessons**: mark decisions that AI informed; search lessons across
  projects.
- **AI update inbox**: see below.
- **Export and backup** (Settings): Excel or CSV export (all projects or selected ones;
  sticky notes only if you tick the box); manual backup; restore.

## Updating Personal PM from Claude (`/pm-update`)

At the end of a Claude session, run `/pm-update`. It writes one JSON file into
`<data folder>/inbox/` (format: `docs/AI_UPDATE_FORMAT.md`). Personal PM imports new files when it
starts and when you press **Scan inbox now**.

- Sessions, links, lessons, new actions, decisions and outputs are applied automatically and
  marked 🤖 AI-generated.
- Proposed status changes, action closures and outputs marked Accepted wait under **Waiting
  for your confirmation**: Approve or Reject.
- A file for an unknown project, or one containing text that looks like a key or password,
  is **held**. Map it to a project and import, or discard it.
- A malformed file moves to `inbox/rejected/` with an `.error.txt` explaining why. Fix it and
  save it again with the same `update_id`.
- Importing the same file twice changes nothing.

## Backup and restore

**Settings → Export and backup → Create backup now** writes a zip into
`backups/` containing the database and your project files. To restore, pick a backup, tick
the confirmation box and press **Restore**. Personal PM first saves the current state as a
`pre_restore` backup. Back up before upgrading the app.

## New in v0.2

- **AI spend:** record usage costs per month, split each subscription across projects by
  percentage, set budgets. The unallocated remainder shows at portfolio level. Empty means
  unknown, not zero.
- **Prompt library:** prompts, system instructions, CLAUDE.md files, skills and agent
  configurations, with versions, tags and project links. Content that looks like a key or
  password is refused.
- **Milestones:** enable the module on a project. `/pm-update` files can add or update them.
- **Weekly review:** active and stale projects, sessions, time, outputs, decisions, lessons
  and spend for a period, with Excel export.
- **Alerts:** breaches (stale, overdue, over budget, failed backup) and warnings (
  upcoming milestones, review waiting). Thresholds go under `[alerts]` in `config.local.toml`.
- **Automatic backup:** once a day at start-up when data changed; `[backup] auto` and
  `retention` in `config.local.toml`. A backup is also taken before any migration.
- **Engineering track:** *Engineering setup* (project code, currency, units, working calendar,
  phases, disciplines, templates), *WBS* tree, *Documents* (numbering
  PROJECT-DISCIPLINE-TYPE-SEQUENCE, revisions that are never overwritten, workflow,
  duplicate and missing-file checks).
- **Import:** *Import* page reads Excel or CSV for the selected project. Download the template,
  upload the file, read the preview, then import. Nothing is imported unless every row is
  valid; an error report lists each problem by row and column. Dates must be YYYY-MM-DD.

## New in v0.3

- **Schedule:** activities (ID, WBS element, working-day duration, planned and actual dates,
  owner, status), dependencies (FS, SS, FF, SF with lag), a Gantt chart with the critical path in
  a separate colour, float per activity, and a "critical path only" filter. Set a deadline to see
  negative float. Activities without a duration are listed as unscheduled, never guessed.
- **Baselines:** save a snapshot, approve it (an approved baseline is frozen), and compare the
  current plan with the latest approved baseline (Late, Early, On baseline, New, Removed).
- **Deliverables:** the Engineering Deliverables Register. A deliverable can be planned before
  its document exists; link the document, WBS element and schedule activity, record the
  submission date, and track internal and client review and client comments. Filter by
  discipline. The report section lists overdue submissions, reviews waiting on the client and
  comments to resolve, with a CSV download; the same items appear on the Alerts page.
- **Progress:** set the cumulative percentage for each workflow stage, then approve the weights
  with your name. Changing a weight withdraws the approval. Progress is shown per project,
  discipline and WBS branch; cancelled documents are left out and planned deliverables with no
  document count as 0 %.
- **Import:** a *WBS elements* template. Parents must exist or appear earlier in the file.

## New in v0.4

Enable the **Procurement** module for an Engineering project on the Projects page first.

- **Vendors:** register with category, contact, status (Prospective, Approved, On hold,
  Blacklisted), a 1-5 rating (leave empty when not evaluated) and performance notes. A
  blacklisted vendor cannot be chosen for a package or purchase order.
- **Packages:** each package can link a vendor, WBS element, schedule activity and engineering
  deliverables. Move it through the stages with a date; going back needs a note and the history
  is kept. Required, forecast and actual delivery dates drive the Delivery status: Overdue (the
  required date has passed and nothing is delivered), Forecast late (forecast after required),
  On track, Delivered, or Unknown when no required date is set.
- **Purchase orders:** add orders on the package. The total ignores cancelled orders and says
  how many orders have no value; it is blank, not zero, when nothing is known.
- **Vendor documents:** list what the vendor must submit, record receipt and review result.
- **Alerts:** overdue deliveries and overdue vendor documents are breaches; forecast-late
  deliveries are warnings.
- **Import and export:** a *Procurement packages* import template; vendors, packages and
  purchase orders appear in the Excel export.

## Known limitations (v0.3)

No resource allocation or earned value yet; no procurement, cost control or reports (v0.4
onward). The Gantt does not draw dependency arrows.

## New look (UI refresh)

- **Navigation** is grouped into Overview, Work, AI, Records, Engineering and System. Engineering pages appear only for Engineering projects, and only for the modules enabled on that project.
- **Portfolio** opens with six figures (active projects, on track, stale, overdue actions, outputs to review, AI spend against budget), charts for sessions per week by tool, projects by status, action flow, done per day and spend by month, then the overdue and due-soon list and the project table. Quick capture sits at the bottom.
- **Project cockpit** (Work > Project cockpit) shows one Personal project: goal, next action, six figures, milestone timeline, action flow, burn-up, actions done per day, overdue and due-soon actions, and recent decisions and lessons (add one with the form on that card). The **Note** button keeps a sticky note that saves as you leave the box.
- **Action board** keeps the same five columns, with counts, coloured headers, priority and due chips, a red border on overdue cards, and "Show N more" when a column is long. Use the selector on a card to move it.
- A dash means the value is unknown; it never means zero.
- The font (Inter) and all charts ship with the app, so everything works offline.
- **Alert threshold:** `client_review_days` under `[alerts]` sets how long a client review may stay open before it is flagged (default 14).

## Confirming AI updates

Status changes and "close action" items wait on the **AI update inbox** page until you approve them (one by one or **Approve all**). Portfolio and the cockpit show how many are waiting.
