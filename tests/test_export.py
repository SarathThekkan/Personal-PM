import io
from datetime import date

import pandas as pd
import pytest

from app.services import export as E
from app.services import projects as P
from app.services import registers as R

FORBIDDEN = ("key", "password", "token", "secret")


@pytest.fixture
def data(session):
    a = P.create_project(session, name="Alpha", status="Active")
    b = P.create_project(session, name="Beta", status="Paused")
    t = R.create_tool(session, "Claude", monthly_cost=20)
    R.create_action(session, a.id, "A1", board_status="Next", due_date=date(2026, 12, 1))
    R.create_action(session, a.id, "A2", board_status="Done")
    R.create_action(session, b.id, "B1")
    R.create_session(session, a.id, date(2026, 12, 9), t.id, "worked", duration_minutes=30)
    R.create_decision(session, a.id, "Use SQLite", ai_input=True)
    R.create_lesson(session, a.id, "tests first")
    R.create_link(session, a.id, "repository", "https://example.com/r")
    R.create_output(session, a.id, "report", output_type="document")
    return a, b


def test_every_register_exports(session, data):
    frames = E.export_all(session)
    assert set(frames) == set(E.REGISTERS)
    assert len(frames["actions"]) == 3 and len(frames["projects"]) == 2
    assert frames["ai_sessions"].iloc[0]["Minutes"] == 30


def test_filters_by_project_and_column(session, data):  # AT-011
    a, _b = data
    only_a = E.register_frame(session, "actions", project_ids=[a.id])
    assert sorted(only_a["Title"]) == ["A1", "A2"]
    nxt = E.register_frame(session, "actions", equals={"Board status": "Next"})
    assert list(nxt["Title"]) == ["A1"]
    assert list(E.register_frame(session, "projects", equals={"Status": "Paused"})["Name"]) == ["Beta"]


def test_archived_excluded_unless_requested(session, data):
    a, _ = data
    R.archive_record(session, R.list_actions(session, a.id)[0])
    assert len(E.register_frame(session, "actions", project_ids=[a.id])) == 1
    assert len(E.register_frame(session, "actions", project_ids=[a.id], include_archived=True)) == 2


def test_xlsx_round_trip_with_filtered_registers(session, data):  # AT-011
    a, _ = data
    frames = E.export_all(session, project_ids=[a.id])
    raw = E.to_xlsx_bytes(frames)
    book = pd.read_excel(io.BytesIO(raw), sheet_name=None)
    assert set(book) == set(E.REGISTERS)
    assert sorted(book["actions"]["Title"]) == ["A1", "A2"]


def test_csv_utf8_and_formula_injection_guard(session, data):
    a, _ = data
    R.create_action(session, a.id, "=HYPERLINK(\"http://evil\")")
    csv = E.to_csv_bytes(E.register_frame(session, "actions", project_ids=[a.id])).decode("utf-8-sig")
    assert "'=HYPERLINK" in csv
    back = pd.read_csv(io.StringIO(csv))
    assert "Title" in back.columns


def test_unknown_values_stay_empty_not_zero(session, data):
    a, _ = data
    t = R.find_tool(session, "Claude")
    R.create_session(session, a.id, date(2026, 12, 10), t.id, "no duration")
    frame = E.register_frame(session, "ai_sessions", project_ids=[a.id])
    assert frame["Minutes"].isna().sum() == 1


def test_no_secret_columns_in_exports(session, data):  # AT-021
    for name, frame in E.export_all(session).items():
        for col in frame.columns:
            assert not any(w in col.lower() for w in FORBIDDEN), (name, col)


def test_unknown_register(session):
    with pytest.raises(ValueError):
        E.register_frame(session, "nope")
