---
name: pm-update
description: Log the current work session to Personal PM as an update file. Use when the user says /pm-update, "update Personal PM" or "log this session to my project tracker".
---

# Personal PM session update

Write one JSON file into the Personal PM inbox. Personal PM imports it when the app starts, or
when the user presses **Check inbox now** on Export and backup. Do it in one pass; do not ask
the user to fill in a form.

## 1. Find the project and the inbox

Project ID, first that exists:

1. `.personal_pm.json` in the repository or working-folder root:
   `{"project_id": "PER-001", "project_name": "My project"}`
2. A line in CLAUDE.md such as `Personal PM project: PER-001`.
3. The ID the user states.

If none exists, ask once for the ID shown on the Projects page (`PER-` and three digits), then
offer to create `.personal_pm.json`. Never invent an ID. If the repository is public, make sure
`.personal_pm.json` is in `.gitignore`.

Inbox folder, first that exists: `"inbox"` in `.personal_pm.json`; `$PERSONAL_PM_DATA_DIR/inbox`;
the default line at the end of this file. If there is none, ask.

The inbox folder must already exist. If it does not, never create it: Personal PM has been moved.
Tell the user, and ask for the new location.

## 2. Collect facts

Use this conversation, `git log` and `git diff --stat` for the session, and the project's plan,
TODO or progress files. Only real facts.

- `actions`: every task finished in this session with `"status": "Done"`, and open tasks with
  `"Next"`, `"In progress"`, `"Blocked"` or `"Backlog"`. Actions are matched by title, so copy
  the title of an earlier update (see `inbox/processed/`) for the same task.
- `decisions`, `lessons`: one sentence each, only ones made or learned in this session.
- `milestones`: only those that are new or changed; matched by name.
- `next_action`: the one next step.

Never include keys, tokens, passwords or client-confidential content. No transcripts or code.

## 3. Write the file

Name: `<YYYY-MM-DDTHHMM>_<project_id>.json`. Write it once, complete.

```json
{
  "schema": "pm-update/1",
  "project_id": "PER-001",
  "date": "2026-12-14",
  "next_action": "Wire the valve",
  "actions": [
    {"title": "Buy hoses", "status": "Done"},
    {"title": "Wire the valve", "status": "Next", "due_date": "2026-12-20", "priority": "High"}
  ],
  "decisions": ["Use drip hoses for the raised beds"],
  "lessons": ["Test the valve before mounting it"],
  "milestones": [{"name": "First watering", "status": "Planned", "target_date": "2027-03-01"}]
}
```

Allowed: `status` of an action `Backlog`, `Next`, `In progress`, `Blocked`, `Done`; `priority`
`Low`, `Medium`, `High`, `Critical`; milestone `status` `Planned`, `In progress`, `Achieved`,
`Missed`. Dates are `YYYY-MM-DD`. Leave out what you do not know; other keys are rejected.

## 4. Report

Reply in three lines or fewer: the file name, the next action, and that it appears after the app
is started or the inbox is checked.
