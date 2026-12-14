import io
from datetime import date, datetime

import pandas as pd
import pytest

from app.services import projects as P
from app.services import registers as R
from app.services import spend as S
from app.services import weekly_review as W

TODAY = date(2026, 12, 20)
START, END = W.default_period(TODAY)


@pytest.fixture
def world(session):
    a = P.create_project(session, name="Active one", status="Active", next_action="Ship v1")
    old = P.create_project(session, name="Old one", status="Active")
    paused = P.create_project(session, name="Paused", status="Paused")
    for p in (a, old, paused):
        p.created_at = datetime(2026, 10, 1)
    t = R.create_tool(session, "Claude", monthly_cost=20)
    R.create_session(session, a.id, date(2026, 12, 18), t.id, "in", duration_minutes=30)
    R.create_session(session, a.id, date(2026, 12, 19), t.id, "in no duration")
    R.create_session(session, a.id, date(2026, 12, 1), t.id, "out of period")
    R.create_session(session, old.id, date(2026, 11, 1), t.id, "old", duration_minutes=5)
    out = R.create_output(session, a.id, "report")
    out.created_at = datetime(2026, 12, 19)
    dec = R.create_decision(session, a.id, "Use SQLite", ai_input=True)
    dec.created_at = datetime(2026, 12, 15)
    les = R.create_lesson(session, a.id, "tests first")
    les.created_at = datetime(2026, 12, 1)  # outside the period
    act = R.create_action(session, a.id, "Write docs", board_status="Next")
    act.updated_at = datetime(2026, 12, 19)
    S.set_allocation(session, t.id, a.id, 50)
    S.add_usage_cost(session, a.id, "2026-12", 4.0)
    return a, old


def test_period_default():
    assert (START, END) == (date(2026, 12, 14), date(2026, 12, 20))


def test_review_sections(session, world):
    r = W.build_review(session, START, END, 14)
    assert [p["Project"] for p in r.projects] == ["PER-001 · Active one", "PER-002 · Old one"]
    assert [s["Project"] for s in r.stale] == ["PER-002 · Old one"]  # paused excluded
    assert len(r.sessions) == 2 and {s["Summary"] for s in r.sessions} == {"in", "in no duration"}
    assert r.sessions_by_project_tool == [{"Project": "PER-001", "Tool": "Claude", "Sessions": 2}]
    assert r.time_spent == [{"Project": "PER-001", "Minutes (known)": 30,
                             "Sessions without duration": 1}]
    assert [o["Output"] for o in r.outputs] == ["report"]
    assert [d["Decision"] for d in r.decisions] == ["Use SQLite"]
    assert r.lessons == []
    assert "PER-001: Ship v1" in r.focus_suggestions
    assert "PER-001 ACT-0001: Write docs" in r.focus_suggestions


def test_spend_section_and_unknown(session, world):
    r = W.build_review(session, START, END, 14)
    row = next(x for x in r.spend if x["Project"] == "PER-001")
    assert (row["Usage"], row["Subscription share"], row["Total"]) == (4.0, 10.0, 14.0)
    other = next(x for x in r.spend if x["Project"] == "PER-002")
    assert other["Total"] is None  # unknown, not zero
    unalloc = next(x for x in r.spend if x["Project"] == "Unallocated subscriptions")
    assert unalloc["Total"] == 10.0


def test_time_spent_all_unknown_is_none(session):
    p = P.create_project(session, name="p", status="Active")
    t = R.create_tool(session, "T")
    R.create_session(session, p.id, date(2026, 12, 19), t.id, "x")
    r = W.build_review(session, START, END, 14)
    assert r.time_spent[0]["Minutes (known)"] is None


def test_excel_export(session, world):
    r = W.build_review(session, START, END, 14)
    book = pd.read_excel(io.BytesIO(W.review_xlsx(r, "Finish importer")), sheet_name=None)
    assert {"Summary", "Sessions", "Time spent", "AI spend", "Focus suggestions"} <= set(book)
    assert book["Summary"].iloc[0]["Planned focus (your note)"] == "Finish importer"
    assert len(book["Sessions"]) == 2


def test_empty_database(session):
    r = W.build_review(session, START, END, 14)
    assert r.projects == [] and r.sessions == []
    W.review_xlsx(r)  # still produces a workbook
