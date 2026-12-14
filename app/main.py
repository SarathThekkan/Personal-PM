"""Personal PM entry point: navigation shell for Phase 1 pages."""
from datetime import date

import streamlit as st

from app.database.migrate import MigrationError
from app.integrations import backup, inbox
from app.services import alerts as alert_service
from app.services import projects as project_service
from app.ui import components as C
from app.ui import shell
from app.utils.runtime import db_session, get_settings
from app.utils.ui import current_project_id, project_selector

PAGES = [(i.path, i.title, i.icon, i.default) for i in shell.all_items()]


def scan_inbox_on_start() -> None:
    """Import new update files once per browser session (PAI-024)."""
    if st.session_state.get("inbox_scanned"):
        return
    st.session_state["inbox_scanned"] = True
    with db_session() as session:
        outcomes = inbox.scan_inbox(session, get_settings())
    waiting = [o for o in outcomes if o.disposition in ("held", "rejected")]
    if waiting:
        st.toast(f"{len(waiting)} inbox file(s) need attention (see AI update inbox).")


def backup_on_start() -> None:
    """Automatic backup once per browser session when due (BAK-002)."""
    if st.session_state.get("backup_checked"):
        return
    st.session_state["backup_checked"] = True
    if backup.run_auto_backup(get_settings()):
        st.toast("Automatic backup created.")


def show_alert_count() -> None:
    """Sidebar summary so breaches are visible from every page."""
    with db_session() as session:
        found = alert_service.compute_alerts(session, date.today(), get_settings())
    breaches = sum(1 for a in found if a.severity == alert_service.BREACH)
    if found:
        st.sidebar.html(
            "Alerts " + C.chip_html(f"{breaches} breach", "breach")
            + " " + C.chip_html(f"{len(found) - breaches} warning", "warning"))


def main() -> None:
    st.set_page_config(page_title="Personal PM", page_icon=":material/dashboard:", layout="wide")
    shell.show_logo()
    try:
        scan_inbox_on_start()
        backup_on_start()
        project_selector()
        show_alert_count()
    except MigrationError as exc:
        st.error(str(exc))
        st.stop()
    with db_session() as session:
        pid = current_project_id()
        project = project_service.get_project(session, pid) if pid is not None else None
        navigation = shell.build_navigation(project)
    navigation.run()


if __name__ == "__main__":
    main()
