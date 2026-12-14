"""Notices shared by several pages."""
from __future__ import annotations

import streamlit as st
from sqlalchemy.orm import Session

from app.services import update_import as updates


def pending_notice(session: Session, project_id: int | None = None) -> None:
    """Say that AI updates wait for confirmation, so unchanged figures are not a surprise."""
    n = updates.pending_count(session, project_id)
    if n:
        st.warning(f"{n} AI update item(s) are waiting for your confirmation. Completion and "
                   "status figures change only after you approve them on the AI update inbox page.",
                   icon=":material/inbox:")
