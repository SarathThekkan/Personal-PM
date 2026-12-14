"""AI spend calculations (SRS 5.9, PAI-015/016, OD-013). Pure functions.

Unknown is never zero (SRS 5.8): a project with no usage records and no allocations has
`total=None`; a subscription with no monthly cost is reported as incomplete, not as 0.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Allocation:
    tool: str
    monthly_cost: float | None
    share_percent: float


@dataclass
class ProjectSpend:
    usage: float | None
    subscription: float | None
    total: float | None
    incomplete: list[str] = field(default_factory=list)  # tools allocated without a cost


def _r(value: float) -> float:
    return round(value + 1e-9, 2)


def project_spend(usage_amounts: Iterable[float], allocations: Iterable[Allocation]) -> ProjectSpend:
    """Usage-based costs plus the allocated share of each subscription for one month."""
    usage_list = list(usage_amounts)
    alloc_list = list(allocations)
    usage = _r(sum(usage_list)) if usage_list else None
    known = [a for a in alloc_list if a.monthly_cost is not None]
    sub = _r(sum(a.monthly_cost * a.share_percent / 100 for a in known)) if known else None
    incomplete = [a.tool for a in alloc_list if a.monthly_cost is None]
    parts = [v for v in (usage, sub) if v is not None]
    return ProjectSpend(usage, sub, _r(sum(parts)) if parts else None, incomplete)


def unallocated_subscription(tools: Iterable[tuple[str, float | None, float]]) -> float | None:
    """Subscription cost not charged to any project. `tools` are (name, monthly_cost,
    total allocated percent). None when no tool has a known cost."""
    parts = [cost * max(0.0, 100.0 - allocated) / 100
             for _name, cost, allocated in tools if cost is not None]
    return _r(sum(parts)) if parts else None


def budget_status(spent: float | None, budget: float | None) -> str | None:
    """'over', 'at limit', 'ok', or None when spend or budget is unknown."""
    if spent is None or budget is None:
        return None
    if spent > budget:
        return "over"
    return "at limit" if spent == budget else "ok"


def validate_share(existing_other_percent: float, new_percent: float) -> str | None:
    """Error text when a share is out of range or the tool would be over-allocated."""
    if not 0 <= new_percent <= 100:
        return "share must be between 0 and 100 percent"
    if existing_other_percent + new_percent > 100 + 1e-9:
        return (f"allocations for this tool would total "
                f"{existing_other_percent + new_percent:g}% (maximum 100%)")
    return None
