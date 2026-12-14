from datetime import date

import pytest

from app.services import projects as P
from app.services import registers as R
from app.services.errors import ValidationError


@pytest.fixture
def pid(session):
    return P.create_project(session, name="p").id


def test_action_ids_per_project(session, pid):
    other = P.create_project(session, name="q").id
    a1 = R.create_action(session, pid, "one")
    a2 = R.create_action(session, pid, "two")
    b1 = R.create_action(session, other, "x")
    assert (a1.business_id, a2.business_id, b1.business_id) == ("ACT-0001", "ACT-0002", "ACT-0001")


def test_action_archive_keeps_id_unique(session, pid):
    a1 = R.create_action(session, pid, "one")
    R.archive_record(session, a1)
    assert R.create_action(session, pid, "two").business_id == "ACT-0002"
    assert [a.title for a in R.list_actions(session, pid)] == ["two"]
    assert len(R.list_actions(session, pid, include_archived=True)) == 2


def test_action_validation_and_done_timestamp(session, pid):
    with pytest.raises(ValidationError):
        R.create_action(session, pid, "")
    with pytest.raises(ValidationError):
        R.create_action(session, pid, "x", board_status="Weird")
    a = R.create_action(session, pid, "x")
    R.update_action(session, a.id, board_status="Done")
    assert a.completed_at is not None
    R.update_action(session, a.id, board_status="Next")
    assert a.completed_at is None


def test_action_status_change_audited(session, pid):
    from sqlalchemy import select

    from app.database.models import AuditLog
    a = R.create_action(session, pid, "x")
    R.update_action(session, a.id, board_status="Next", due_date=date(2026, 12, 31))
    fields = {r.field for r in session.scalars(select(AuditLog).where(AuditLog.entity_type == "action"))}
    assert fields == {"board_status", "due_date"}


def test_tools_and_project_tools(session, pid):
    t = R.create_tool(session, "Claude Code", tool_type="coding agent", monthly_cost=20)
    with pytest.raises(ValidationError):
        R.create_tool(session, "Claude Code")
    with pytest.raises(ValidationError):
        R.create_tool(session, "x", tool_type="magic")
    assert R.get_or_create_tool(session, "Claude Code").id == t.id
    R.set_project_tool(session, pid, t.id, "builder")
    R.set_project_tool(session, pid, t.id, "lead builder")
    links = R.list_project_tools(session, pid)
    assert len(links) == 1 and links[0].role == "lead builder"


def test_quick_capture_session_and_unknown_duration(session, pid):
    t = R.create_tool(session, "Claude")
    s = R.create_session(session, pid, date(2026, 12, 9), t.id, "did things")
    assert s.business_id == "SES-0001"
    assert s.duration_minutes is None and s.duration_basis == "unknown"
    s2 = R.create_session(session, pid, date(2026, 12, 9), t.id, "more", duration_minutes=30)
    assert s2.duration_basis == "reported"
    with pytest.raises(ValidationError):
        R.create_session(session, pid, date(2026, 12, 9), t.id, "  ")
    with pytest.raises(ValidationError):
        R.create_session(session, pid, date(2026, 12, 9), t.id, "x", duration_minutes=-1)


def test_links_and_outputs(session, pid):
    R.create_link(session, pid, "repository", "https://example.com/r", "src")
    with pytest.raises(ValidationError):
        R.create_link(session, pid, "repository", "https://example.com/r")
    with pytest.raises(ValidationError):
        R.create_link(session, pid, "bogus", "x")
    o = R.create_output(session, pid, "model.py", output_type="code")
    assert o.verification_status == "Not reviewed"
    R.update_output(session, o.id, verification_status="Tested")
    with pytest.raises(ValidationError):
        R.update_output(session, o.id, verification_status="Great")


def test_decisions_and_lessons(session, pid):
    d = R.create_decision(session, pid, "Use SQLite", ai_input=True)
    assert d.ai_input and d.business_id == "DEC-0001"
    ls = R.create_lesson(session, pid, "tests first")
    assert ls.business_id == "LES-0001"
    with pytest.raises(ValidationError):
        R.create_decision(session, pid, "")


def test_unknown_project(session):
    from app.services.errors import NotFoundError
    with pytest.raises(NotFoundError):
        R.create_action(session, 999, "x")


def test_session_model_field_does_not_clash(session, pid):
    t = R.create_tool(session, "T")
    s = R.create_session(session, pid, date(2026, 12, 9), t.id, "x", model="claude-x")
    assert s.model == "claude-x"


def test_search_lessons_across_projects(session, pid):
    other = P.create_project(session, name="q").id
    R.create_lesson(session, pid, "Tests first gives cleaner models", category="prompting")
    R.create_lesson(session, other, "Pin the library versions", category="tooling")
    assert len(R.search_lessons(session, "")) == 2
    assert [x.lesson for x in R.search_lessons(session, "TESTS")] == [
        "Tests first gives cleaner models"]
    assert len(R.search_lessons(session, "tooling")) == 1
    assert R.search_lessons(session, "nothing") == []
