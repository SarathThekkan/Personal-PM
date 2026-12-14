from app.calculations.spend import (
    Allocation,
    budget_status,
    project_spend,
    unallocated_subscription,
    validate_share,
)


def test_at020_known_case():
    """Tool A 20.00/month: 50% to P1, 25% to P2, 25% unallocated.
    Tool B 100.00/month: 100% to P1. P1 usage 12.50 + 7.25; P2 usage 3.00."""
    a, b = "A", "B"
    p1 = project_spend([12.50, 7.25], [Allocation(a, 20.0, 50), Allocation(b, 100.0, 100)])
    p2 = project_spend([3.00], [Allocation(a, 20.0, 25)])
    assert (p1.usage, p1.subscription, p1.total) == (19.75, 110.0, 129.75)
    assert (p2.usage, p2.subscription, p2.total) == (3.0, 5.0, 8.0)
    assert unallocated_subscription([(a, 20.0, 75), (b, 100.0, 100)]) == 5.0


def test_unknown_is_not_zero():
    empty = project_spend([], [])
    assert (empty.usage, empty.subscription, empty.total) == (None, None, None)
    only_usage = project_spend([4.0], [])
    assert (only_usage.subscription, only_usage.total) == (None, 4.0)


def test_subscription_without_cost_is_incomplete_not_zero():
    r = project_spend([], [Allocation("Free tier", None, 100), Allocation("A", 10.0, 50)])
    assert r.subscription == 5.0 and r.incomplete == ["Free tier"]
    only_unknown = project_spend([], [Allocation("X", None, 100)])
    assert only_unknown.total is None and only_unknown.incomplete == ["X"]


def test_explicit_zero_usage_is_a_recorded_zero():
    assert project_spend([0.0], []).total == 0.0


def test_unallocated_ignores_unknown_costs():
    assert unallocated_subscription([("X", None, 0)]) is None
    assert unallocated_subscription([("A", 30.0, 0), ("X", None, 0)]) == 30.0
    assert unallocated_subscription([("A", 30.0, 100)]) == 0.0


def test_rounding_to_cents():
    r = project_spend([], [Allocation("A", 10.0, 33.33)])
    assert r.subscription == 3.33


def test_budget_status():
    assert budget_status(10, 20) == "ok"
    assert budget_status(20, 20) == "at limit"
    assert budget_status(20.01, 20) == "over"
    assert budget_status(None, 20) is None and budget_status(5, None) is None


def test_validate_share():
    assert validate_share(50, 50) is None
    assert "maximum 100" in validate_share(60, 50)
    assert validate_share(0, -1) and validate_share(0, 101)
