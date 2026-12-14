"""AI spend use cases (PAI-015, PAI-016, SRS 5.9, OD-013)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.orm import Session

from app.calculations import spend as calc
from app.database.connection import utcnow
from app.database.models import (
    AITool,
    AIUsageCost,
    Project,
    SpendBudget,
    SubscriptionAllocation,
)
from app.database.repositories import base
from app.services import projects as project_service
from app.services import registers as reg
from app.services.errors import NotFoundError, ValidationError

_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def month_key(value: date) -> str:
    return f"{value.year:04d}-{value.month:02d}"


def _check_month(month: str) -> str:
    if not _MONTH.match(month or ""):
        raise ValidationError("month must look like 2026-12")
    return month


def add_usage_cost(
    session: Session, project_id: int, month: str, amount: float, *,
    tool_id: int | None = None, currency: str | None = None, note: str | None = None,
    **provenance: str | None,
) -> AIUsageCost:
    project_service.get_project(session, project_id)
    if amount < 0:
        raise ValidationError("amount must not be negative")
    if tool_id is not None and base.get(session, AITool, tool_id) is None:
        raise NotFoundError(f"tool {tool_id} not found")
    return base.add(session, AIUsageCost(
        project_id=project_id, month=_check_month(month), amount=amount, tool_id=tool_id,
        currency=currency or None, note=note or None, **provenance))


def list_usage_costs(session: Session, project_id: int | None = None,
                     month: str | None = None) -> list[AIUsageCost]:
    conditions = [AIUsageCost.archived_at.is_(None)]
    if project_id is not None:
        conditions.append(AIUsageCost.project_id == project_id)
    if month:
        conditions.append(AIUsageCost.month == month)
    return base.list_where(session, AIUsageCost, *conditions,
                           order_by=(AIUsageCost.month.desc(), AIUsageCost.id.desc()))


def list_allocations(session: Session, *, tool_id: int | None = None,
                     project_id: int | None = None) -> list[SubscriptionAllocation]:
    conditions = [SubscriptionAllocation.archived_at.is_(None)]
    if tool_id is not None:
        conditions.append(SubscriptionAllocation.tool_id == tool_id)
    if project_id is not None:
        conditions.append(SubscriptionAllocation.project_id == project_id)
    return base.list_where(session, SubscriptionAllocation, *conditions)


def allocated_percent(session: Session, tool_id: int) -> float:
    return sum(a.share_percent for a in list_allocations(session, tool_id=tool_id))


def set_allocation(session: Session, tool_id: int, project_id: int,
                   percent: float) -> SubscriptionAllocation:
    """Set the share of a tool's subscription charged to a project (replaces any earlier share)."""
    project_service.get_project(session, project_id)
    if base.get(session, AITool, tool_id) is None:
        raise NotFoundError(f"tool {tool_id} not found")
    mine = next((a for a in list_allocations(session, tool_id=tool_id, project_id=project_id)),
                None)
    others = allocated_percent(session, tool_id) - (mine.share_percent if mine else 0.0)
    problem = calc.validate_share(others, percent)
    if problem:
        raise ValidationError(problem)
    if mine is None:
        mine = base.add(session, SubscriptionAllocation(
            tool_id=tool_id, project_id=project_id, share_percent=percent))
    else:
        mine.share_percent = percent
        session.flush()
    return mine


def set_budget(session: Session, project_id: int | None, amount: float | None) -> SpendBudget | None:
    """Set (or clear with None) the monthly budget for a project, or overall (project_id None)."""
    if project_id is not None:
        project_service.get_project(session, project_id)
    if amount is not None and amount < 0:
        raise ValidationError("budget must not be negative")
    existing = get_budget(session, project_id)
    if amount is None:
        if existing is not None:
            existing.archived_at = utcnow()
            session.flush()
        return None
    if existing is None:
        return base.add(session, SpendBudget(project_id=project_id, monthly_amount=amount))
    existing.monthly_amount = amount
    session.flush()
    return existing


def get_budget(session: Session, project_id: int | None) -> SpendBudget | None:
    cond = SpendBudget.project_id.is_(None) if project_id is None \
        else SpendBudget.project_id == project_id
    rows = base.list_where(session, SpendBudget, cond, SpendBudget.archived_at.is_(None))
    return rows[0] if rows else None


def project_month_spend(session: Session, project_id: int, month: str) -> calc.ProjectSpend:
    _check_month(month)
    usage = [u.amount for u in list_usage_costs(session, project_id, month)]
    allocs = []
    for a in list_allocations(session, project_id=project_id):
        tool = base.get(session, AITool, a.tool_id)
        allocs.append(calc.Allocation(tool.name, tool.monthly_cost, a.share_percent))
    return calc.project_spend(usage, allocs)


@dataclass
class ProjectSpendRow:
    project: Project
    spend: calc.ProjectSpend
    budget: float | None
    status: str | None


@dataclass
class PortfolioSpend:
    month: str
    rows: list[ProjectSpendRow] = field(default_factory=list)
    unallocated: float | None = None
    total: float | None = None
    overall_budget: float | None = None
    overall_status: str | None = None


def portfolio_spend(session: Session, month: str) -> PortfolioSpend:
    """Per-project spend for a month plus unallocated subscription cost at portfolio level."""
    _check_month(month)
    result = PortfolioSpend(month)
    for project in project_service.list_projects(session):
        spend = project_month_spend(session, project.id, month)
        b = get_budget(session, project.id)
        budget = b.monthly_amount if b else None
        result.rows.append(ProjectSpendRow(project, spend, budget,
                                           calc.budget_status(spend.total, budget)))
    tools = [(t.name, t.monthly_cost, allocated_percent(session, t.id))
             for t in reg.list_tools(session)]
    result.unallocated = calc.unallocated_subscription(tools)
    parts = [r.spend.total for r in result.rows if r.spend.total is not None]
    if result.unallocated is not None:
        parts.append(result.unallocated)
    result.total = round(sum(parts), 2) if parts else None
    ob = get_budget(session, None)
    result.overall_budget = ob.monthly_amount if ob else None
    result.overall_status = calc.budget_status(result.total, result.overall_budget)
    return result
