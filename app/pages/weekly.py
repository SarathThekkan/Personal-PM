from datetime import date

import pandas as pd
import streamlit as st

from app.services import dashboard as dash
from app.services import weekly_review as svc
from app.ui import charts
from app.ui import components as C
from app.utils.runtime import db_session, get_settings
from app.utils.ui import page_header

page_header("Weekly review", "Active projects, stale projects, sessions, time, outputs, "
            "decisions, lessons and AI spend for a period.")


def _table(title: str, rows: list[dict], note: str | None = None) -> None:
    st.subheader(title)
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        if note:
            st.caption(note)
    else:
        st.caption("Nothing in this period.")


def _show() -> None:
    default_start, default_end = svc.default_period(date.today())
    c1, c2 = st.columns(2)
    start = c1.date_input("From", default_start)
    end = c2.date_input("To", default_end)
    if start > end:
        st.error("The start date must not be after the end date.")
        return
    with db_session() as session:
        review = svc.build_review(session, start, end, get_settings().stale_days)
    known, missing = None, 0
    mins = [r["Minutes (known)"] for r in review.time_spent if r["Minutes (known)"] is not None]
    if mins:
        known = sum(mins)
    missing = sum(r["Sessions without duration"] for r in review.time_spent)
    C.kpi_strip([
        C.Kpi("Sessions", len(review.sessions)),
        C.Kpi("Time logged", None if known is None else f"{known // 60} h {known % 60:02d} min",
              context=f"{missing} without duration" if missing else None),
        C.Kpi("Outputs", len(review.outputs)), C.Kpi("Decisions", len(review.decisions)),
        C.Kpi("Lessons", len(review.lessons)),
        C.Kpi("Stale projects", len(review.stale), chip="Stale" if review.stale else None),
    ])
    with C.card("Sessions by day and tool"):
        days, series = dash.sessions_by_day_and_tool(review.sessions, start, end)
        charts.show(charts.stacked_bars(days, series), "No AI sessions in this period.")
    _table("Active personal projects", review.projects)
    _table("Stale projects", review.stale)
    _table("AI sessions", review.sessions)
    _table("Sessions by project and tool", review.sessions_by_project_tool)
    _table("Time spent", review.time_spent,
           "Minutes count only sessions with a recorded duration; an empty value means unknown.")
    _table("Outputs produced", review.outputs)
    _table("Decisions recorded", review.decisions)
    _table("Lessons recorded", review.lessons)
    _table(f"AI spend, {review.spend_month}", review.spend,
           "Empty totals are unknown, not zero.")
    st.subheader("Planned focus for next week")
    if review.focus_suggestions:
        st.write("\n".join(f"- {s}" for s in review.focus_suggestions))
    focus = st.text_area("Your focus note (included in the export)")
    st.download_button(
        "Download review (Excel)", svc.review_xlsx(review, focus),
        file_name=f"pm_weekly_review_{end:%Y%m%d}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


_show()
