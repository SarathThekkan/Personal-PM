"""Plotly charts with the `personal_pm` template (UI spec section 5). Each builder returns a figure,
or None when there is nothing to draw so the page can show `empty_state` instead. Missing
values stay gaps; they are never drawn as zero (SRS 5.8)."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from typing import Any

import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from app.ui import tokens as T
from app.ui.components import empty_state

TEMPLATE_NAME = "personal_pm"


def _build_template() -> go.layout.Template:
    axis = {"gridcolor": T.GRID, "zeroline": False, "linecolor": T.GRID,
            "tickfont": {"size": 12, "color": T.TEXT_2}, "title": {"font": {"size": 12}},
            "automargin": True}  # without it the 8 px margins clip the tick labels
    return go.layout.Template(layout=go.Layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": f"{T.FONT_FAMILY}, {T.FONT_FALLBACK}", "size": 12, "color": T.TEXT_2},
        xaxis=axis, yaxis=axis, colorway=list(T.SERIES),
        legend={"orientation": "h", "x": 1, "xanchor": "right", "y": 1.12, "yanchor": "bottom",
                "font": {"size": 12, "color": T.TEXT_2}},
        margin={"l": 8, "r": 8, "t": 24, "b": 8},
        hoverlabel={"bgcolor": T.CARD, "font": {"color": T.TEXT, "size": 12}},
    ))


pio.templates[TEMPLATE_NAME] = _build_template()


def _fig(height: int = 280) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(template=TEMPLATE_NAME, height=height)
    return fig


def _has_values(values: Sequence[float | None]) -> bool:
    return any(v is not None for v in values)


def series_colour(index: int) -> str:
    return T.SERIES[index % len(T.SERIES)]


def _flat_dates(fig: go.Figure, labels: Sequence[str], most: int = 5) -> None:
    """Horizontal date labels, thinned to fit a narrow card; the latest is always shown."""
    step = -(-len(labels) // most)
    fig.update_xaxes(tickangle=0, tickmode="array", tickvals=list(labels)[::-1][::step][::-1])


def stacked_bars(periods: Sequence[str], series: Mapping[str, Sequence[float | None]]):
    """Sessions per week by tool: one stacked trace per series, in series colour order."""
    if not periods or not series or not any(_has_values(v) for v in series.values()):
        return None
    fig = _fig()
    for i, (name, values) in enumerate(series.items()):
        fig.add_bar(x=list(periods), y=list(values), name=name, marker_color=series_colour(i))
    fig.update_layout(barmode="stack")
    top = max((sum(v or 0 for v in vals) for vals in zip(*series.values(), strict=False)), default=0)
    if top <= 6:  # small whole-number counts: no half-step ticks
        fig.update_yaxes(dtick=1, tickformat="d")
    _flat_dates(fig, periods)
    return fig


def donut(parts: Mapping[str, float], centre_label: str | None = None,
          colours: Mapping[str, str] | None = None):
    """Composition chart. `colours` maps a part name to a colour (for status donuts);
    otherwise parts take the series colours in order."""
    shown = {k: v for k, v in parts.items() if v and v > 0}
    if not shown:
        return None
    palette = [(colours or {}).get(k, series_colour(i)) for i, k in enumerate(shown)]
    fig = _fig(240)
    fig.add_pie(labels=list(shown), values=list(shown.values()), hole=0.65, sort=False,
                marker={"colors": palette, "line": {"color": T.CARD, "width": 2}},
                textinfo="none")
    if centre_label:
        fig.add_annotation(text=centre_label, showarrow=False,
                           font={"size": 20, "color": T.TEXT})
    return fig


def status_bars(counts: Mapping[str, int], colours: Mapping[str, str]):
    """One horizontal bar per status in the given order, each with its count."""
    if not any(counts.values()):
        return None
    names, values = list(counts), list(counts.values())
    fig = _fig(240)
    fig.add_bar(x=values, y=names, orientation="h", marker_color=[colours[n] for n in names],
                text=[str(v) for v in values], textposition="outside", cliponaxis=False,
                textfont={"size": 13, "color": T.TEXT}, width=0.6, showlegend=False,
                hovertemplate="%{y}: %{x}<extra></extra>")
    fig.update_xaxes(visible=False, range=[0, max(values) * 1.15])
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def burnup(periods: Sequence[str], done: Sequence[float | None], scope: Sequence[float | None]):
    """Done (blue) against total scope (slate)."""
    if not periods or not (_has_values(done) or _has_values(scope)):
        return None
    fig = _fig()
    fig.add_scatter(x=list(periods), y=list(scope), name="Scope", mode="lines",
                    line={"color": T.PLANNED, "width": 2})
    fig.add_scatter(x=list(periods), y=list(done), name="Done", mode="lines",
                    line={"color": T.ACTUAL, "width": 2})
    _flat_dates(fig, periods)
    return fig


def sparkline(values: Sequence[float | None]):
    values = list(values)
    if not _has_values(values):
        return None
    fig = _fig(48)
    fig.add_scatter(y=values, mode="lines", line={"color": T.ACTUAL, "width": 2},
                    hoverinfo="skip", showlegend=False)
    fig.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig



def _cutoff(fig: go.Figure, x: Any) -> None:
    fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=1, yref="paper",
                  line={"color": T.CUTOFF, "width": 1.5, "dash": "dash"})


def s_curve(periods: Sequence[str], planned: Sequence[float | None],
            actual: Sequence[float | None], forecast: Sequence[float | None] | None = None,
            cutoff: str | None = None):
    """Planned = slate, actual = blue, forecast = blue dashed, cut-off = red dashed line."""
    if not periods or not (_has_values(planned) or _has_values(actual)):
        return None
    fig = _fig()
    fig.add_scatter(x=list(periods), y=list(planned), name="Planned", mode="lines",
                    line={"color": T.PLANNED, "width": 2})
    fig.add_scatter(x=list(periods), y=list(actual), name="Actual", mode="lines",
                    line={"color": T.ACTUAL, "width": 2})
    if forecast is not None and _has_values(forecast):
        fig.add_scatter(x=list(periods), y=list(forecast), name="Forecast", mode="lines",
                        line={"color": T.FORECAST, "width": 2, "dash": "dash"})
    if cutoff is not None:
        _cutoff(fig, cutoff)
    return fig


def _cumulative(values: Sequence[float | None]) -> list[float | None]:
    total, out = 0.0, []
    for v in values:
        if v is None:
            out.append(None)
        else:
            total += v
            out.append(total)
    return out


def period_and_cumulative(periods: Sequence[str], planned_pct: Sequence[float | None],
                          actual_pct: Sequence[float | None]):
    """Period bars (planned slate, actual blue) with cumulative lines in the same colours."""
    if not periods or not (_has_values(planned_pct) or _has_values(actual_pct)):
        return None
    fig = _fig()
    fig.add_bar(x=list(periods), y=list(planned_pct), name="Planned (period)",
                marker_color=T.PLANNED)
    fig.add_bar(x=list(periods), y=list(actual_pct), name="Actual (period)",
                marker_color=T.ACTUAL)
    fig.add_scatter(x=list(periods), y=_cumulative(planned_pct), name="Planned (cumulative)",
                    mode="lines", line={"color": T.PLANNED, "width": 2})
    fig.add_scatter(x=list(periods), y=_cumulative(actual_pct), name="Actual (cumulative)",
                    mode="lines", line={"color": T.ACTUAL, "width": 2})
    fig.update_layout(barmode="group")
    return fig


def evm_bars(pv: float | None, ev: float | None, ac: float | None):
    """Planned value (slate), earned value (blue), actual cost (teal). Unknown stays a gap."""
    if pv is None and ev is None and ac is None:
        return None
    fig = _fig(240)
    fig.add_bar(x=["PV", "EV", "AC"], y=[pv, ev, ac], showlegend=False,
                marker_color=[T.PLANNED, T.ACTUAL, T.SERIES[1]])
    return fig


KIND_COLOURS = {"Achieved": T.STATUS["good"][0], "Critical": T.STATUS["breach"][0],
                "Other": T.SERIES[3]}
NAME_CHARS = 36  # longer names are cut on the axis and shown whole on hover


def _kind(row: Mapping[str, Any]) -> str:
    return "Achieved" if row.get("achieved") else "Critical" if row.get("critical") else "Other"


def _short(name: str) -> str:
    return name if len(name) <= NAME_CHARS else name[:NAME_CHARS - 1].rstrip() + "\u2026"


def _diamonds(fig: go.Figure, rows: Sequence[Mapping[str, Any]]) -> None:
    if not rows:
        return
    colours = [T.SERIES[0] if _kind(r) == "Other" else KIND_COLOURS[_kind(r)] for r in rows]
    fig.add_scatter(x=[r["start"] for r in rows], y=[r["name"] for r in rows], mode="markers",
                    marker={"symbol": "diamond", "size": 13, "color": colours}, name="Milestone",
                    hovertemplate="%{y}: %{x|%d %b %Y}<extra></extra>", cliponaxis=False)


def _month_step(rows: Sequence[Mapping[str, Any]], labels: int = 5) -> str:
    """Month tick spacing that leaves room for horizontal labels."""
    first = min(r["start"] for r in rows)
    last = max(r["end"] for r in rows)
    months = (last.year - first.year) * 12 + last.month - first.month + 1
    return f"M{max(1, -(-months // labels))}"


def timeline(rows: Sequence[Mapping[str, Any]], today: date | datetime | str | None = None,
             scale: str = "month"):
    """Gantt/milestone timeline. Each row: name, start, end, critical (bool), milestone (bool).
    Activities are bars, milestones diamonds; achieved ones are green, critical ones red; today is a red dashed line."""
    usable = [r for r in rows if r.get("start") and r.get("end")]
    if not usable:
        return None
    frame = [{"Name": r["name"], "Start": r["start"],
              "Finish": r["start"] if r.get("milestone") else r["end"],
              "Kind": _kind(r)} for r in usable]
    names = [f["Name"] for f in frame]
    fig = px.timeline(frame, x_start="Start", x_end="Finish", y="Name", color="Kind",
                      color_discrete_map=KIND_COLOURS,
                      category_orders={"Name": names})
    _diamonds(fig, [r for r in usable if r.get("milestone")])
    fig.update_yaxes(categoryorder="array", categoryarray=names, tickmode="array",
                     tickvals=names, ticktext=[_short(n) for n in names])
    fig.update_layout(template=TEMPLATE_NAME, height=max(200, 36 * len(frame) + 60),
                      showlegend=False, margin={"l": 8, "r": 8, "t": 24, "b": 32})
    fig.update_yaxes(autorange="reversed", title=None, automargin=True)
    if scale == "month":
        fig.update_xaxes(title=None, dtick=_month_step(usable), tickformat="%b\n%Y", tickangle=0)
    else:
        fig.update_xaxes(title=None, dtick=7 * 86_400_000, tickformat="%d %b")
    if today is not None:
        _cutoff(fig, today)
    return fig


def show(fig: go.Figure | None, empty_message: str = "No data yet.") -> None:
    """Render a figure with the template untouched, or the empty state."""
    if fig is None:
        empty_state(empty_message)
    else:
        st.plotly_chart(fig, theme=None, width="stretch", config={"displayModeBar": False})
