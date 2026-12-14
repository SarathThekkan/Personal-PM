# Questions for the owner

Claude Code adds questions here only for major errors or owner
decisions (see CLAUDE.md). Answer below each question and change the
status to **Answered**. Claude Code applies answers at the start of the
next session.

Template:

```
## Q-000 Short title
- Status: Open | Answered | Closed
- Blocking: T<nn> (or "none")
- Type: Major error | Owner decision
- Context: what happened, what was tried
- Options: A) ... B) ...
- Recommendation: A, because ...
- Owner answer: A (EPMCS, public, MIT). Repository created 2026-12-09: the original EPMCS repository
```

## Q-001 Create the public GitHub repository
- Status: Answered
- Blocking: first push only (local work continues)
- Type: Owner decision
- Context: the repository will be public. Name, visibility, and license
  are hard to change once published.
- Options: A) Name `EPMCS`, public, MIT license. B) Other name/license.
- Recommendation: A.
- Owner answer: A (EPMCS, public, MIT). Repository created 2026-12-09: the original EPMCS repository

## Q-002 Visual sign-off of the new UI
- Status: Open
- Blocking: none
- Type: Owner decision
- Context: U01-U09 are built (theme, shell, Portfolio, Project cockpit, Action board, other pages) and checked against the design spec and mockups with demo data. Colour, spacing and chart choices are my reading of the spec; only you can say if it looks right.
- Options: A) Approve as is. B) List the pages or details to change.
- Recommendation: A after a quick look at Portfolio, Project cockpit and Action board (run `run_epmcs.bat`).
- Owner answer:
