# Owner guide — running Personal PM development with Claude Code

## One-time setup (about 20 minutes)

1. Install Python 3.12 or later, Git, GitHub CLI (`gh`), and Claude Code.
2. Run `gh auth login` and sign in to GitHub.
3. Answer Q-001 in `docs/OWNER_QUESTIONS.md` (repo name, license).
4. Open a terminal in this folder and start `claude`.

## Daily routine (two sync windows)

- Start a session: `/pm-next` (optionally add a goal, e.g.
  "/pm-next finish week 1"). Claude pulls in window 1, then works
  task by task, committing locally.
- End of day: Claude runs `/pm-sync push` (window 2) and
  `/pm-update`, which drops a session file into your Personal PM inbox.
- You only need to look at `docs/OWNER_QUESTIONS.md` when Claude tells
  you a question is open. Progress is in `docs/PROGRESS.md`.

For fewer permission prompts you can run Claude Code in auto mode; the
deny rules in `.claude/settings.json` and the sync guard still apply.

## Allowing an extra sync on one day

Create `.claude/allow_extra_sync` containing today's date, for example
`2026-12-09`. It is ignored by Git and only works for that date.
