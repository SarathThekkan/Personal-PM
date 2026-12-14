from datetime import date

import pandas as pd
import streamlit as st

from app.services import alerts as svc
from app.utils.runtime import db_session, get_settings
from app.utils.ui import page_header

page_header("Alerts", "Breaches are conditions that are true now; warnings are approaching "
            "or waiting for you. Thresholds are set in config.local.toml under [alerts].")


def _show() -> None:
    settings = get_settings()
    with db_session() as session:
        found = svc.compute_alerts(session, date.today(), settings)
    if not found:
        st.success("No alerts.")
        return
    for severity, title in ((svc.BREACH, "Breaches"), (svc.WARNING, "Warnings")):
        rows = [a for a in found if a.severity == severity]
        st.subheader(f"{title} ({len(rows)})")
        if rows:
            st.dataframe(pd.DataFrame([{"Type": a.kind, "Project": a.project or "",
                                        "Message": a.message} for a in rows]),
                         hide_index=True, width="stretch")
        else:
            st.caption("None.")
    th = settings.alerts
    st.caption(f"Thresholds: output review {th.output_review_days} days, renewal "
               f"{th.renewal_days} days, milestone {th.milestone_days} days, stale "
               f"{settings.stale_days} days.")


_show()
