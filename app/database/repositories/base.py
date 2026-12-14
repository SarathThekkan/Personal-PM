"""Thin data access helpers. No business rules here."""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session


def get[T](session: Session, model: type[T], record_id: int) -> T | None:
    return session.get(model, record_id)


def add[T](session: Session, record: T) -> T:
    session.add(record)
    session.flush()
    return record


def list_where[T](session: Session, model: type[T], *conditions: Any, order_by: Any = None) -> list[T]:
    stmt = select(model).where(*conditions)
    if order_by is not None:
        stmt = stmt.order_by(*order_by) if isinstance(order_by, tuple) else stmt.order_by(order_by)
    return list(session.scalars(stmt))


def max_sequence(session: Session, model: Any, prefix: str, *conditions: Any) -> int:
    """Highest numeric suffix among business IDs starting with `prefix-` (0 if none)."""
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$")
    best = 0
    for (bid,) in session.execute(select(model.business_id).where(*conditions)):
        m = pattern.match(bid or "")
        if m:
            best = max(best, int(m.group(1)))
    return best
