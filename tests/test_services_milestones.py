from datetime import date

import pytest

from app.services import milestones as M
from app.services import projects as P
from app.services.errors import NotFoundError, ValidationError


@pytest.fixture
def pid(session):
    return P.create_project(session, name="p").id


def test_create_ids_and_validation(session, pid):
    a = M.create_milestone(session, pid, "Prototype works")
    b = M.create_milestone(session, pid, "Beta", target_date=date(2027, 1, 1))
    assert (a.business_id, b.business_id) == ("MIL-0001", "MIL-0002")
    assert a.status == "Planned" and a.target_date is None  # no baseline needed
    with pytest.raises(ValidationError):
        M.create_milestone(session, pid, " ")
    with pytest.raises(ValidationError):
        M.create_milestone(session, pid, "x", status="Done")
    with pytest.raises(ValidationError, match="already exists"):
        M.create_milestone(session, pid, "prototype WORKS")


def test_status_changes_set_achieved_date_and_audit(session, pid):
    from sqlalchemy import select

    from app.database.models import AuditLog
    m = M.create_milestone(session, pid, "Ship")
    M.update_milestone(session, m.id, status="Achieved")
    assert m.achieved_on == date.today()
    M.update_milestone(session, m.id, status="In progress")
    assert m.achieved_on is None
    rows = list(session.scalars(select(AuditLog).where(AuditLog.entity_type == "milestone")))
    assert [r.new_value for r in rows] == ["Achieved", "In progress"]
    with pytest.raises(NotFoundError):
        M.update_milestone(session, 99, status="Planned")


def test_overdue_rule(session, pid):
    late = M.create_milestone(session, pid, "late", target_date=date(2026, 1, 1))
    done = M.create_milestone(session, pid, "done", target_date=date(2026, 1, 1), status="Achieved")
    none = M.create_milestone(session, pid, "none")
    today = date(2026, 12, 9)
    assert M.is_overdue(late, today) and not M.is_overdue(done, today) and not M.is_overdue(none, today)


def test_new_personal_projects_have_the_milestones_module(session):
    from app.services import projects as P
    assert P.module_enabled(P.create_project(session, name="m"), "milestones")


def test_start_date_is_optional_and_not_after_the_target(session):
    from datetime import date

    import pytest

    from app.services import milestones as M
    from app.services import projects as P
    from app.services.errors import ValidationError
    p = P.create_project(session, name="s")
    m = M.create_milestone(session, p.id, "a", target_date=date(2027, 1, 10),
                           start_date=date(2027, 1, 1))
    assert m.start_date == date(2027, 1, 1)
    with pytest.raises(ValidationError):
        M.update_milestone(session, m.id, start_date=date(2027, 2, 1))
    with pytest.raises(ValidationError):
        M.update_milestone(session, m.id, target_date=date(2026, 12, 1))
    with pytest.raises(ValidationError):
        M.create_milestone(session, p.id, "b", target_date=date(2027, 1, 1),
                           start_date=date(2027, 1, 2))
