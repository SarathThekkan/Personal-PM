---
name: pm-sync
description: Run one of the two daily GitHub sync windows for Personal PM (pull at start of day, push at end of day). Use when the user says /pm-sync, or when pm-next calls for a sync.
---

# Personal PM GitHub sync window

At most two sync windows per day (enforced by
`.claude/hooks/git_sync_guard.py`). Do all remote work for this window
in one go, within 30 minutes. Argument: `pull` (start of day) or
`push` (end of day). With no argument: `push` if there are local
commits not on the remote, otherwise `pull`.

## Before the window (local, unlimited)

1. `git status` must be clean: commit or stash work in progress.
2. For `push`: `pytest -q` and `ruff check .` must pass. Do not push a
   red build; fix it first or push only the last green commit.
3. For `push`: run `python scripts/check_public_safety.py`. If it
   reports anything, fix it (remove the file from the commit, add it to
   `.gitignore`) before continuing. If something sensitive is already
   in local history, stop and add an owner question; do not push.

## The window (remote)

- `pull`: `git pull --rebase origin main`. If the rebase has conflicts
  you cannot resolve with confidence, run `git rebase --abort`, record
  an owner question, and continue working locally.
- `push`: `git pull --rebase origin main`, re-run `pytest -q` if
  anything came in, then `git push origin main` and push new tags with
  `git push origin <tag>`.

## First push ever (one-time owner decision)

If the repository has no remote yet, do not create it yourself. Add an
owner question asking the owner to confirm: repository name (default
`Personal PM`), visibility public, license (default MIT). After the owner
answers, create it in a sync window with
`gh repo create <name> --public --source . --remote origin --push`.

## If the guard blocks you

Do not retry or work around it. Keep committing locally; the push
happens in the next window. Note it in `docs/PROGRESS.md`.

Afterwards, report in one line: window used (1/2 or 2/2), commits
pushed or pulled, and CI status if `gh run list --limit 1` is
available within the same window.
