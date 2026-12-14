---
name: pm-next
description: Continue Personal PM development autonomously. Use when the user says /pm-next, "continue", "keep building", or starts a work session on Personal PM.
---

# Continue Personal PM development

Work through the plan without asking the owner, following CLAUDE.md.

1. **Start of session**
   - Read `docs/PROGRESS.md` (last entries), `docs/OWNER_QUESTIONS.md`
     (answered items first: apply the answers), and the newest plan in
     `docs/plans/`.
   - If no sync window has been used today and a remote exists, run
     `/pm-sync pull` first.
   - Run `pytest -q`. If the suite is red from earlier work, fixing it
     is the first task.

2. **Pick the next task**: the first task in the plan that is not done
   and not blocked by an open owner question. Note its SRS requirement
   and acceptance-test IDs.

3. **Do the task**: tests first, then code, then `pytest -q` and
   `ruff check .` clean. Update `docs/PROGRESS.md`, tick the task in
   the plan, commit locally as `P<nn>: <summary>`.

4. **Repeat** with the next task until the user's stated session goal
   is met, or the context is getting long (then finish the current
   task, commit, and write a short "Resume here" note at the top of
   `docs/PROGRESS.md`).

5. **Blocked?** Add the question to `docs/OWNER_QUESTIONS.md` with your
   recommended option, mark the task blocked in the plan, and continue
   with the next unblocked task. Stop only when nothing unblocked is
   left, and say so in one short message listing the open questions.

6. **Plan finished?** When all tasks are done: run the full test suite, write release notes in `docs/releases/v<version>.md`, tag locally, then stop and tell the owner in one short message.

7. **End of day**: run `/pm-sync push`.
