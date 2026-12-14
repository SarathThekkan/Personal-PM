# Owner guide

## Use the app

See [the user manual](USER_MANUAL.md). What the app is for: [SPEC.md](SPEC.md).

## Develop with Claude Code

One-time setup: install Python 3.12 or later, Git, GitHub CLI (`gh`) and Claude Code, run
`gh auth login`, then start `claude` in the repository folder.

- Start a session with `/pm-next`, optionally with a goal. Claude works task by task and
  commits locally.
- GitHub sync is limited to two 30-minute windows a day. `/pm-sync pull` or `/pm-sync push`
  uses one.
- Questions for you are in [OWNER_QUESTIONS.md](OWNER_QUESTIONS.md); progress is in
  [PROGRESS.md](PROGRESS.md); design choices are in [DECISIONS.md](DECISIONS.md).

The deny rules in `.claude/settings.json` and the sync guard apply in every permission mode.

## Allow an extra sync on one day

Create `.claude/allow_extra_sync` containing today's date, for example `2026-12-09`. Git ignores
it, and it works only for that date.
