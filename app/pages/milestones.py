from datetime import date

import pandas as pd
import streamlit as st

from app import domain
from app.services import milestones as svc
from app.services.errors import NotFoundError, ValidationError
from app.utils.runtime import db_session
from app.utils.ui import page_header, require_module, selected_project

page_header("Milestones", "Lightweight milestones; no schedule baseline needed.")


def _show() -> None:
    with db_session() as session:
        project = selected_project(session)
        if not require_module(project, "milestones", "milestones"):
            return
        with st.form("add_milestone", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
            name = c1.text_input("Milestone")
            status = c2.selectbox("Status", domain.MILESTONE_STATUSES)
            start = c3.date_input("Start date (optional)", value=None)
            target = c4.date_input("Target date (optional)", value=None)
            if st.form_submit_button("Add milestone"):
                try:
                    svc.create_milestone(session, project.id, name, status=status,
                                         start_date=start, target_date=target)
                    session.commit()
                    st.rerun()
                except ValidationError as exc:
                    session.rollback()
                    st.error(str(exc))
        rows = svc.list_milestones(session, project.id)
        if not rows:
            st.caption("No milestones yet.")
            return
        today = date.today()
        st.dataframe(pd.DataFrame([{
            "ID": m.business_id, "Milestone": m.name, "Status": m.status,
            "Start": m.start_date, "Target": m.target_date, "Achieved": m.achieved_on,
            "Overdue": "yes" if svc.is_overdue(m, today) else "",
            "Source": "AI-generated" if m.ai_generated else "",
        } for m in rows]), hide_index=True, width="stretch")
        labels = {f"{m.business_id} · {m.name}": m.id for m in rows}
        pick = st.selectbox("Milestone to change", list(labels))
        current = next(m for m in rows if m.id == labels[pick])
        new = st.selectbox("New status", domain.MILESTONE_STATUSES, key="ms_new")
        if st.button("Update status"):
            _save(session, current.id, status=new)
        start = st.date_input("New start date", value=current.start_date,
                              key=f"ms_start_{current.id}")
        if st.button("Update start date", disabled=start is None):
            _save(session, current.id, start_date=start)
        target = st.date_input("New target date", value=current.target_date,
                               key=f"ms_date_{current.id}")
        if st.button("Update target date", disabled=target is None):
            _save(session, current.id, target_date=target)


def _save(session, milestone_id: int, **changes) -> None:
    try:
        svc.update_milestone(session, milestone_id, **changes)
        session.commit()
        st.rerun()
    except (ValidationError, NotFoundError) as exc:
        session.rollback()
        st.error(str(exc))


_show()
