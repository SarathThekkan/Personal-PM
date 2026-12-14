from datetime import date

import pytest

from app.services import projects as P
from app.services import registers as R
from app.services import spend as S
from app.services.errors import NotFoundError, ValidationError

MONTH = "2026-12"


@pytest.fixture
def world(session):
    p1 = P.create_project(session, name="P1", status="Active")
    p2 = P.create_project(session, name="P2", status="Active")
    a = R.create_tool(session, "A", monthly_cost=20)
    b = R.create_tool(session, "B", monthly_cost=100)
    free = R.create_tool(session, "Free")  # no known cost
    return p1, p2, a, b, free


def test_month_key():
    assert S.month_key(date(2026, 3, 9)) == "2026-03"


def test_at020_end_to_end(session, world):
    p1, p2, a, b, _free = world
    S.add_usage_cost(session, p1.id, MONTH, 12.50)
    S.add_usage_cost(session, p1.id, MONTH, 7.25, tool_id=a.id)
    S.add_usage_cost(session, p1.id, "2026-11", 999)  # other month ignored
    S.add_usage_cost(session, p2.id, MONTH, 3.0)
    S.set_allocation(session, a.id, p1.id, 50)
    S.set_allocation(session, a.id, p2.id, 25)
    S.set_allocation(session, b.id, p1.id, 100)
    r1 = S.project_month_spend(session, p1.id, MONTH)
    r2 = S.project_month_spend(session, p2.id, MONTH)
    assert (r1.usage, r1.subscription, r1.total) == (19.75, 110.0, 129.75)
    assert r2.total == 8.0
    pf = S.portfolio_spend(session, MONTH)
    assert pf.unallocated == 5.0
    assert pf.total == 142.75  # 129.75 + 8.00 + 5.00 unallocated


def test_validation(session, world):
    p1, p2, a, *_ = world
    with pytest.raises(ValidationError):
        S.add_usage_cost(session, p1.id, "2026-13", 1)
    with pytest.raises(ValidationError):
        S.add_usage_cost(session, p1.id, MONTH, -1)
    with pytest.raises(NotFoundError):
        S.add_usage_cost(session, 999, MONTH, 1)
    S.set_allocation(session, a.id, p1.id, 70)
    with pytest.raises(ValidationError, match="maximum 100"):
        S.set_allocation(session, a.id, p2.id, 40)
    S.set_allocation(session, a.id, p1.id, 60)  # re-setting replaces, not adds
    S.set_allocation(session, a.id, p2.id, 40)
    assert S.allocated_percent(session, a.id) == 100


def test_unknown_stays_unknown(session, world):
    p1, _p2, _a, _b, free = world
    assert S.project_month_spend(session, p1.id, MONTH).total is None
    S.set_allocation(session, free.id, p1.id, 100)
    r = S.project_month_spend(session, p1.id, MONTH)
    assert r.total is None and r.incomplete == ["Free"]


def test_budgets_and_status(session, world):
    p1, *_ = world
    S.add_usage_cost(session, p1.id, MONTH, 30)
    S.set_budget(session, p1.id, 25)
    S.set_budget(session, None, 500)
    pf = S.portfolio_spend(session, MONTH)
    row = next(r for r in pf.rows if r.project.id == p1.id)
    assert (row.budget, row.status) == (25, "over")
    assert pf.overall_status == "ok"
    S.set_budget(session, p1.id, None)  # clear
    assert S.get_budget(session, p1.id) is None
    with pytest.raises(ValidationError):
        S.set_budget(session, p1.id, -5)


def test_archived_project_excluded_from_portfolio(session, world):
    p1, p2, *_ = world
    P.archive_project(session, p2.id)
    assert [r.project.id for r in S.portfolio_spend(session, MONTH).rows] == [p1.id]
