# Personal PM user manual

Personal PM tracks your personal and hobby projects. It runs on your computer and needs no
internet connection.

## Start

1. Install Python 3.12 or later and run `python -m pip install -r requirements.txt` once.
2. Double-click `run_personal_pm.bat`, or run `python -m streamlit run app/main.py`.

The app opens in your browser. Other devices on your network cannot reach it.

## First steps

1. **Projects > New project.** A name is enough. Set the status to Active for work in progress.
2. Pick the project in the sidebar. The cockpit, action board and milestones follow that choice.
3. Add actions on the **Action board** and dated goals on **Milestones**.

## Pages

- **Portfolio**: all projects at a glance, with filters for status, category and data
  classification. A project is **Stale** when it is Active with no activity for 14 days.
- **Alerts**: stale projects, overdue actions and milestones, milestones due within 7 days, and
  a failed backup.
- **Weekly review**: pick a period to see active and stale projects, decisions and lessons.
  Add a focus note and download the review as Excel.
- **Projects**: click a project in the list to open its cockpit. Create, edit, archive and
  reopen here too. A project can be Completed only when it has a
  definition of done.
- **Project cockpit**: goal, next action, figures, charts, and what is due. Milestones shows the
  next five that are open; **Show all** adds the rest, with achieved ones in green. In the **Notes**
  card, choose Decision or Lesson, write a line and press **Add**. The yellow **Note** button
  opens a sticky note that saves when you click outside the box.
- **Action board**: move a card with its selector. Overdue cards have a red border.
- **Milestones**: add milestones and change their status and dates.

A dash means the value is unknown; it never means zero.

## Updates from Claude (`/pm-update`)

At the end of a Claude session, run `/pm-update`. It writes a file into the data folder's
`inbox/`. Personal PM imports it when the app starts, or when you press **Check inbox now** on
Export and backup. It can change the next action and add or update actions, milestones,
decisions and lessons, without asking first. The same title or text is never added twice.

To link a project folder, put this `.personal_pm.json` in its root (keep it out of public
repositories), with the ID shown on the Projects page:

```json
{"project_id": "PER-001", "project_name": "My project"}
```

A file that cannot be read, names an unknown project or looks like it holds a key or password
moves to `inbox/rejected/`, with the reason beside it.

## Export, backup and restore

On **Settings > Export and backup**:

- **Export**: choose registers and projects, then download Excel (CSV for a single register).
  Sticky notes are included only if you tick the box.
- **Backup**: **Create backup now** writes a zip of the database and project files into the
  data folder's `backups/`. Copy it to another drive to protect against disk failure.
- **Restore**: pick a backup, tick the confirmation and press **Restore**. The current data is
  first saved as a `pre_restore` backup.

The app also backs up by itself before an upgrade, and daily when data has changed.

## Where your data lives

In the folder named by the `PERSONAL_PM_DATA_DIR` environment variable, or `data_dir` in
`config.local.toml`, or else `../PersonalPM_DATA` next to the repository.

Optional settings in `config.local.toml` (never committed):

```toml
data_dir = "D:/MyData/PersonalPM"
stale_days = 14

[alerts]
milestone_days = 7

[backup]
auto = true
retention = 14   # automatic backups to keep; manual ones are never removed
```
