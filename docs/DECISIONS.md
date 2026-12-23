# Decisions

| Date | Decision | Reason | Alternatives |
|---|---|---|---|
| 2026-12-14 | Dashboard "notes" = recent decisions and lessons | They are the existing note-like records; the sticky note (P05) already floats on the cockpit | Show sticky-note text in a card |
| 2026-12-14 | Removed the AI-session quick capture, AI-tool filter and column, and "outputs to review" from the dashboards | The plan's goal drops AI-tool registers; data and tables are kept | Keep quick capture |
| 2026-12-14 | P02 also deleted `utils/secrets.py`, `utils/notices.py`, `sample_data/` and `.personal_pm.example.json` | Only the removed AI-update code used them | Keep unused files |
| 2026-12-14 | Sticky notes are never exported; no setting to enable export yet | P06 adds the export UI; an opt-in can go there if wanted | Add a config flag now |
| 2026-12-14 | The Settings page includes Restore, behind a confirmation tick | The user manual and the upgrade error message already promise it | Export and backup only |
| 2026-12-14 | SQLite connections are not pooled | An open pooled connection blocks a restore on Windows | Dispose pools before restoring |
| 2026-12-14 | Decisions and lessons are added from one small form on the cockpit, dated today | Restores the only way to feed the Notes card and weekly review without bringing back the Records pages | Separate Records pages; removing the cards |
| 2026-12-14 | Links and outputs are no longer shown or exported; their tables stay | No page can add them since the fork | Rebuild entry pages; keep read-only columns |
| 2026-12-14 | /pm-update returns in a small form: one file updates one project, applied without review, matched by title so re-imports add nothing | The owner asked for it; a review queue and extra tables are not worth it for one user | The old inbox with confirmations; editing by hand only |
| 2026-12-23 | The page files live in `app/views`, not `app/pages` | Streamlit gives a folder named `pages` its own menu, so a direct link after a restart lost ours | Always open the home page first |
| 2026-12-23 | An imported Done action is completed on the date of its file, and counts in scope from that day at the latest | Late imports piled up on the import day | Keep the import time |
