"""Shared UI components (UI spec section 4). The *_html functions are pure and tested; the
thin wrappers render them with Streamlit. Unknown values show an en dash, never 0 (SRS 5.8)."""
from __future__ import annotations

import html
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import streamlit as st

from app.ui import tokens as T

DASH = "\u2013"
CSS_PATH = Path(__file__).with_name("style.css")

# Every status word used in app/domain.py (and the default document stages) -> status colour.
STATUS_STYLE = {
    # project statuses
    "Idea": "neutral", "Planned": "neutral", "Active": "info", "Paused": "neutral",
    "Blocked": "breach", "Completed": "good", "Abandoned": "neutral",
    # action board
    "Backlog": "neutral", "Next": "info", "In progress": "info", "Done": "good",
    # verification
    "Not reviewed": "warning", "Reviewed": "info", "Tested": "good", "Accepted": "good",
    # milestones
    "Achieved": "good", "Missed": "breach",
    # priorities
    "Low": "neutral", "Medium": "info", "High": "warning", "Critical": "critical",
    # document workflow defaults
    "Draft": "neutral", "Internal review": "warning", "Issued for client review": "warning",
    "Client comments": "warning", "Approved": "good", "Cancelled": "neutral",
    # derived flags
    "Negative float": "breach", "Expected": "neutral", "Received": "info", "Delivered": "good", "Forecast late": "warning", "Issued": "good", "Prospective": "neutral", "Blacklisted": "breach", "In review": "warning", "Comments to resolve": "warning",
    "Not submitted": "neutral", "Submitted": "info", "Under review": "warning",
    "Comments received": "warning", "Approved with comments": "good", "Rejected": "breach", "Not started": "neutral", "On hold": "warning", "Overdue": "breach", "Stale": "warning", "On track": "good", "Over budget": "breach",
    "AI": "ai", "AI-generated": "ai",
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def display(value: object) -> str:
    """Text for a possibly unknown value: None or empty becomes an en dash."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return DASH
    return esc(value)


def date_html(value: object) -> str:
    """A date that never wraps inside a narrow table column."""
    return f'<span class="pm-nowrap">{display(value)}</span>'


def status_key(status: str | None) -> str:
    return STATUS_STYLE.get(status or "", "neutral")


def chip_html(text: str, key: str) -> str:
    """A chip with an explicit status colour key (good, warning, breach, ...)."""
    _solid, bg, fg = T.STATUS[key]
    return f'<span class="pm-chip" style="background:{bg};color:{fg}">{esc(text)}</span>'


def status_chip_html(status: str | None) -> str:
    if status is None or not str(status).strip():
        return DASH
    return chip_html(status, status_key(status))


def progress_bar_html(actual: float | None, plan: float | None = None,
                      target: float | None = None) -> str:
    """10 px bar with an optional plan/target marker. Unknown actual shows an empty track."""
    def pct(v: float | None) -> float | None:
        return None if v is None else max(0.0, min(100.0, float(v)))
    a, marks = pct(actual), [m for m in (pct(plan), pct(target)) if m is not None]
    fill = f'<div class="pm-bar-fill" style="width:{a:g}%"></div>' if a is not None else ""
    ticks = "".join(f'<div class="pm-bar-mark" style="left:{m:g}%"></div>' for m in marks)
    return f'<div class="pm-bar">{fill}{ticks}</div>'


@dataclass(frozen=True)
class Kpi:
    label: str
    value: object | None  # None = unknown, shown as an en dash
    context: str | None = None
    chip: str | None = None  # a status word; coloured by STATUS_STYLE
    progress: tuple[float | None, float | None] | None = None  # (actual %, plan %)
    delta: float | None = None  # positive good, negative breach; shown with the progress bar
    delta_unit: str = "pts"


def kpi_html(kpi: Kpi) -> str:
    """One tile: label, value, then ONE of context line, chip, or progress bar with delta."""
    extra = ""
    if kpi.progress is not None:
        extra = progress_bar_html(kpi.progress[0], kpi.progress[1])
        if kpi.delta is not None:
            kind = "good" if kpi.delta >= 0 else "breach"
            sign = "+" if kpi.delta > 0 else "\u2212" if kpi.delta < 0 else ""
            extra += (f'<span class="pm-delta--{kind}">{sign}{abs(kpi.delta):g} '
                      f"{esc(kpi.delta_unit)}</span>")
    elif kpi.chip is not None:
        extra = status_chip_html(kpi.chip)
    elif kpi.context:
        extra = f'<div class="pm-kpi-context">{esc(kpi.context)}</div>'
    return (f'<div class="pm-kpi"><div class="pm-label">{esc(kpi.label)}</div>'
            f'<div class="pm-kpi-value">{display(kpi.value)}</div>{extra}</div>')


def kpi_strip_html(kpis: Sequence[Kpi]) -> str:
    return f'<div class="pm-kpis">{"".join(kpi_html(k) for k in kpis)}</div>'


def legend_html(items: Sequence[tuple[str, str]], kind: str = "square") -> str:
    """items are (label, colour). kind: square, line or dashed."""
    cls = {"square": "", "line": " pm-swatch--line",
           "dashed": " pm-swatch--line pm-swatch--dashed"}[kind]
    prop = "background" if kind == "square" else "border-color"
    return '<div class="pm-legend">' + "".join(
        f'<span class="pm-legend-item"><span class="pm-swatch{cls}" '
        f'style="{prop}:{colour}"></span>{esc(label)}</span>' for label, colour in items
    ) + "</div>"


def page_header_html(title: str, subtitle: str | None = None,
                     chips: Sequence[str] = ()) -> str:
    sub = f'<p class="pm-subtitle">{esc(subtitle)}</p>' if subtitle else ""
    return (f'<div><div class="pm-head"><h1 class="pm-title">{esc(title)}</h1>'
            f'{"".join(status_chip_html(c) for c in chips)}</div>{sub}</div>')


def empty_state_html(message: str) -> str:
    return f'<div class="pm-empty">{esc(message)}</div>'


def table_html(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Plain table. Cells are HTML the caller has already escaped (use display()/chip html)."""
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return (f'<div class="pm-scroll"><table class="pm-table"><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


@cache
def css_text() -> str:
    """Variables and chip-independent rules, generated from the tokens (no colours repeated)."""
    variables = {
        "text": T.TEXT, "text-2": T.TEXT_2, "card": T.CARD, "border": T.CARD_BORDER,
        "track": T.TRACK, "accent": T.ACCENT, "marker": T.TARGET_MARKER,
        "good": T.STATUS["good"][0], "breach": T.STATUS["breach"][0],
        "navy": T.NAVY, "sticky": T.STICKY, "sticky-border": T.STICKY_BORDER,
    }
    root = ":root{" + "".join(f"--pm-{k}:{v};" for k, v in variables.items()) + "}"
    return root + "\n" + CSS_PATH.read_text("utf-8")


def inject_css() -> None:
    """Add the stylesheet once per run."""
    st.html(f"<style>{css_text()}</style>")


# --- Streamlit wrappers -------------------------------------------------------------------------

def status_chip(status: str | None) -> None:
    st.html(status_chip_html(status))


def kpi_strip(kpis: Sequence[Kpi]) -> None:
    st.html(kpi_strip_html(kpis))


def legend(items: Sequence[tuple[str, str]], kind: str = "square") -> None:
    st.html(legend_html(items, kind))


def page_header(title: str, subtitle: str | None = None, chips: Sequence[str] = ()) -> None:
    inject_css()
    st.html(page_header_html(title, subtitle, chips))


def table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    st.html(table_html(headers, rows))


def empty_state(message: str) -> None:
    st.html(empty_state_html(message))


@contextmanager
def card(title: str | None = None) -> Iterator[None]:
    with st.container(border=True):
        if title:
            st.html(f'<p class="pm-card-title">{esc(title)}</p>')
        yield
