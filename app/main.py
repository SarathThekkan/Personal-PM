"""Personal PM entry point: navigation shell for Phase 1 pages."""
from datetime import date

import streamlit as st

from app.database.migrate import MigrationError
from app.integrations import backup
from app.services import alerts as alert_service
from app.services import projects as project_service
from app.services import updates
from app.ui import components as C
from app.ui import shell
from app.utils.runtime import db_session, get_settings
from app.utils.ui import current_project_id, project_selector

PAGES = [(i.path, i.title, i.icon, i.default) for i in shell.all_items()]


def backup_on_start() -> None:
    """Automatic backup once per browser session when due (BAK-002)."""
    if st.session_state.get("backup_checked"):
        return
    st.session_state["backup_checked"] = True
    if backup.run_auto_backup(get_settings()):
        st.toast("Automatic backup created.")


def import_updates_on_start() -> None:
    """Apply waiting /pm-update files once per browser session, after the automatic backup."""
    if st.session_state.get("inbox_checked"):
        return
    st.session_state["inbox_checked"] = True
    results = updates.import_inbox(get_settings(), db_session)
    done = sum(r.ok for r in results)
    if done:
        st.toast(f"{done} update(s) imported.")
    if len(results) > done:
        st.toast(f"{len(results) - done} update(s) not imported. See Export and backup.")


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
        backup_on_start()
        import_updates_on_start()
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
