"""Settings: export and backup."""
from datetime import date

import streamlit as st

from app.integrations import backup
from app.services import export as export_service
from app.services import projects as project_service
from app.services import updates
from app.ui import components as C
from app.utils import runtime
from app.utils.runtime import db_session, get_settings

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
FLASH = "settings_flash"  # (ok, message) from the last backup or restore
CONFIRM = "restore_confirm"
CHOICE = "restore_choice"


def _backup_now() -> None:
    try:
        info = backup.create_backup(get_settings())
        st.session_state[FLASH] = (True, f"Backup created: {info.path.name}")
        st.session_state[CHOICE] = info.path.name
    except backup.BackupError as exc:
        st.session_state[FLASH] = (False, str(exc))


def _restore() -> None:
    settings = get_settings()
    path = settings.backups_dir / st.session_state[CHOICE]
    try:
        backup.restore_backup(settings, path, confirm=st.session_state.get(CONFIRM, False),
                              before_replace=runtime.reset_database_cache)
        message = f"Restored {path.name}. The data from before is kept as a pre_restore backup."
        st.session_state[FLASH] = (True, message)
    except backup.BackupError as exc:
        st.session_state[FLASH] = (False, str(exc))
    st.session_state[CONFIRM] = False


def _export() -> None:
    with C.card("Export"):
        with db_session() as session:
            projects = {f"{p.business_id} · {p.name}": p.id
                        for p in project_service.list_projects(session, include_archived=True)}
        c1, c2 = st.columns(2)
        registers = c1.multiselect("Registers", export_service.EXPORT_CHOICES,
                                   default=list(export_service.EXPORT_CHOICES))
        chosen = c2.multiselect("Projects", list(projects), placeholder="All projects")
        archived = st.checkbox("Include archived records")
        with_notes = st.checkbox("Include sticky notes")
        with db_session() as session:
            frames = export_service.export_selected(
                session, registers, project_ids=[projects[x] for x in chosen] or None,
                include_archived=archived, include_notes=with_notes)
        if not frames:
            st.caption("Choose at least one register.")
            return
        stamp = f"{date.today():%Y%m%d}"
        st.download_button("Download Excel", export_service.to_xlsx_bytes(frames),
                           file_name=f"pm_export_{stamp}.xlsx", mime=XLSX_MIME,
                           icon=":material/download:")
        if len(frames) == 1:
            (name, frame), = frames.items()
            st.download_button("Download CSV", export_service.to_csv_bytes(frame),
                               file_name=f"pm_{name}_{stamp}.csv", mime="text/csv",
                               icon=":material/download:")
        else:
            st.caption("For CSV, choose a single register.")


def _backups() -> None:
    settings = get_settings()
    files = backup.list_backups(settings)
    with C.card("Backup"):
        st.caption(f"A backup holds the database and project files, and is kept in "
                   f"{settings.backups_dir}. An automatic one is also taken before any upgrade.")
        st.button("Create backup now", on_click=_backup_now, type="primary")
        if files:
            C.table(["Backup", "Size (KB)"],
                    [[C.esc(f.name), f"{f.stat().st_size / 1024:,.0f}"] for f in files[:20]])
        else:
            C.empty_state("No backups yet.")
    with C.card("Restore"):
        if not files:
            C.empty_state("Nothing to restore.")
            return
        st.selectbox("Backup to restore", [f.name for f in files], key=CHOICE)
        confirmed = st.checkbox("Replace the current data with this backup", key=CONFIRM)
        st.button("Restore", on_click=_restore, disabled=not confirmed)


def _updates() -> None:
    settings = get_settings()
    with C.card("Updates from Claude"):
        st.caption(f"/pm-update files are read from {settings.inbox_dir} when the app starts.")
        if st.button("Check inbox now"):
            results = updates.import_inbox(settings, db_session)
            if not results:
                st.info("No files are waiting.")
            for r in results:
                (st.success if r.ok else st.error)(f"{r.file}: {r.message}")
        if rejected := updates.rejected_files(settings):
            st.caption("Rejected files, each with its reason beside it in inbox/rejected: "
                       + ", ".join(rejected))


def _show() -> None:
    C.page_header("Export and backup", "Take your data out, or keep a safe copy of it.")
    flash = st.session_state.pop(FLASH, None)
    if flash:
        (st.success if flash[0] else st.error)(flash[1])
    _updates()
    _export()
    _backups()


_show()
