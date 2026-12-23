from datetime import date

import plotly.io as pio

from app.ui import charts as C
from app.ui import tokens as T


def colours(fig):
    return [t.marker.color if t.type in ("bar",) else t.line.color for t in fig.data]


def test_template_is_registered_with_spec_values():
    t = pio.templates["personal_pm"].layout
    assert t.font.size == 12 and t.font.color == T.TEXT_2
    assert t.xaxis.gridcolor == T.GRID and t.xaxis.zeroline is False
    assert t.legend.orientation == "h" and t.legend.xanchor == "right"
    assert t.paper_bgcolor == "rgba(0,0,0,0)"
    assert (t.margin.l, t.margin.r, t.margin.t, t.margin.b) == (8, 8, 24, 8)
    assert list(t.colorway) == list(T.SERIES)


def test_every_builder_returns_none_for_empty_input():
    assert C.stacked_bars([], {}) is None
    assert C.stacked_bars(["w1"], {"Claude": [None]}) is None
    assert C.donut({}) is None and C.donut({"a": 0}) is None
    assert C.burnup([], [], []) is None
    assert C.sparkline([None, None]) is None and C.sparkline([]) is None
    assert C.s_curve([], [], []) is None
    assert C.period_and_cumulative([], [], []) is None
    assert C.evm_bars(None, None, None) is None
    assert C.timeline([]) is None and C.timeline([{"name": "x", "start": None, "end": None}]) is None


def test_stacked_bars_series_order_and_colours():
    fig = C.stacked_bars(["w1", "w2"], {f"t{i}": [i, 1] for i in range(6)})
    assert [t.name for t in fig.data] == [f"t{i}" for i in range(6)]
    assert [t.marker.color for t in fig.data] == [*T.SERIES, T.SERIES[0]]  # cycles after five
    assert fig.layout.barmode == "stack"


def test_donut_uses_status_colours_or_series_order():
    fig = C.donut({"Active": 3, "Blocked": 1, "Empty": 0}, "4", {"Active": T.ACTUAL, "Blocked": "#DC2626"})
    assert list(fig.data[0].labels) == ["Active", "Blocked"]
    assert list(fig.data[0].marker.colors) == [T.ACTUAL, "#DC2626"]
    assert fig.layout.annotations[0].text == "4"
    plain = C.donut({"a": 1, "b": 2})
    assert list(plain.data[0].marker.colors) == list(T.SERIES[:2])


def test_burnup_colours():
    fig = C.burnup(["w1", "w2"], [1, 3], [5, 5])
    assert [(t.name, t.line.color) for t in fig.data] == [("Scope", T.PLANNED), ("Done", T.ACTUAL)]


def test_s_curve_conventions():
    fig = C.s_curve(["a", "b", "c"], [10, 50, 90], [10, 40, None], [None, 40, 80], cutoff="b")
    by = {t.name: t for t in fig.data}
    assert by["Planned"].line.color == T.PLANNED and by["Actual"].line.color == T.ACTUAL
    assert by["Forecast"].line.color == T.ACTUAL and by["Forecast"].line.dash == "dash"
    shape = fig.layout.shapes[0]
    assert shape.line.color == T.CUTOFF and shape.line.dash == "dash"
    assert "Forecast" not in [t.name for t in C.s_curve(["a"], [1], [1]).data]


def test_period_and_cumulative():
    fig = C.period_and_cumulative(["a", "b", "c"], [10, 20, 30], [10, None, 5])
    names = [t.name for t in fig.data]
    assert names == ["Planned (period)", "Actual (period)", "Planned (cumulative)",
                     "Actual (cumulative)"]
    assert list(fig.data[2].y) == [10, 30, 60]
    assert list(fig.data[3].y) == [10, None, 15]  # missing period stays a gap
    assert fig.data[0].marker.color == T.PLANNED and fig.data[1].marker.color == T.ACTUAL


def test_evm_bars():
    fig = C.evm_bars(100, 90, None)
    assert list(fig.data[0].x) == ["PV", "EV", "AC"] and list(fig.data[0].y) == [100, 90, None]
    assert list(fig.data[0].marker.color)[:2] == [T.PLANNED, T.ACTUAL]


def test_timeline_critical_is_red_and_today_line():
    rows = [{"name": "A", "start": date(2026, 12, 1), "end": date(2026, 12, 10), "critical": True},
            {"name": "B", "start": date(2026, 12, 5), "end": date(2026, 12, 20)}]
    fig = C.timeline(rows, today=date(2026, 12, 9))
    by = {t.name: t.marker.color for t in fig.data}
    assert by["Critical"] == T.STATUS["breach"][0] and by["Other"] == T.SERIES[3]
    assert fig.layout.shapes[0].line.dash == "dash"
    assert fig.layout.yaxis.autorange == "reversed"


def test_sparkline_is_minimal():
    fig = C.sparkline([1, 2, None, 4])
    assert fig.layout.xaxis.visible is False and fig.layout.yaxis.visible is False


def test_show_renders_figure_or_empty_state():
    from streamlit.testing.v1 import AppTest
    script = '''
from app.ui import charts as C
C.show(C.donut({"a": 1}), "none")
C.show(None, "Nothing here yet")
'''
    at = AppTest.from_string(script, default_timeout=30).run()
    assert not at.exception, at.exception


def test_timeline_scale_and_milestone_width():
    rows = [{"name": "M", "start": date(2026, 12, 1), "end": date(2026, 12, 1), "milestone": True},
            {"name": "A", "start": date(2026, 12, 1), "end": date(2026, 12, 9)}]
    month = C.timeline(rows)
    assert month.layout.xaxis.dtick == "M1" and month.layout.xaxis.tickformat == "%b\n%Y"
    week = C.timeline(rows, scale="week")
    assert week.layout.xaxis.dtick == 7 * 86_400_000
    bar = next(t for t in month.data if t.name == "Other")
    widths = dict(zip(bar.y, bar.x, strict=True))
    assert widths["M"] == 0  # a milestone is a diamond, not a bar
    assert widths["A"] == 8 * 86_400_000
    diamond = next(t for t in month.data if t.type == "scatter")
    assert diamond.marker.symbol == "diamond" and list(diamond.y) == ["M"]
    assert diamond.marker.size >= 12


def test_timeline_month_labels_are_horizontal_and_thinned():
    rows = [{"name": "A", "start": date(2026, 12, 1), "end": date(2027, 11, 20)}]
    fig = C.timeline(rows)
    assert fig.layout.xaxis.tickangle == 0 and fig.layout.xaxis.dtick == "M3"


def test_timeline_of_only_milestones_keeps_their_order_and_colour():
    rows = [{"name": n, "start": d, "end": d, "milestone": True, "critical": c}
            for n, d, c in (("one", date(2027, 1, 5), False), ("two", date(2027, 2, 5), True))]
    fig = C.timeline(rows)
    diamond = next(t for t in fig.data if t.type == "scatter")
    assert list(diamond.y) == ["one", "two"]
    assert list(diamond.marker.color) == [T.SERIES[0], T.STATUS["breach"][0]]
    assert list(fig.layout.yaxis.categoryarray) == ["one", "two"]


def test_axes_grow_to_fit_their_labels():
    """Tick labels were clipped: 8 px margins with automargin off ("12" showed as "2")."""
    from app.ui import charts
    for fig in (charts.stacked_bars(["01 Dec"], {"Claude": [12]}),
                charts.burnup(["01 Dec"], [1], [2])):
        layout = fig.layout.template.layout
        assert layout.xaxis.automargin is True and layout.yaxis.automargin is True


def test_date_labels_stay_horizontal_and_end_with_the_latest():
    days = [f"{d:02d} Dec" for d in range(1, 15)]
    for fig in (C.burnup(days, [1] * 14, [2] * 14), C.stacked_bars(days, {"Done": [1] * 14})):
        axis = fig.layout.xaxis
        assert axis.tickangle == 0 and len(axis.tickvals) <= 5 and axis.tickvals[-1] == "14 Dec"


def test_status_bars_show_every_status_with_its_count():
    counts = {"Backlog": 53, "Next": 3, "In progress": 17, "Blocked": 0, "Done": 23}
    (bar,) = C.status_bars(counts, T.BOARD_COLOURS).data
    assert bar.orientation == "h" and list(bar.y) == list(counts) and list(bar.x) == [53, 3, 17, 0, 23]
    assert list(bar.marker.color) == [T.BOARD_COLOURS[k] for k in counts]
    assert list(bar.text) == ["53", "3", "17", "0", "23"]
    assert C.status_bars({}, T.BOARD_COLOURS) is None
    assert C.status_bars({"Done": 0}, T.BOARD_COLOURS) is None


def test_timeline_marks_achieved_green_and_shortens_long_names():
    long = "A milestone with a name that is much too long for the axis of a card"
    rows = [{"name": long, "start": date(2027, 1, 5), "end": date(2027, 1, 6), "milestone": True,
             "achieved": True},
            {"name": "bar", "start": date(2027, 1, 5), "end": date(2027, 2, 6), "achieved": True}]
    fig = C.timeline(rows)
    diamond = next(t for t in fig.data if t.type == "scatter")
    assert list(diamond.marker.color) == [T.STATUS["good"][0]]
    assert {t.name: t.marker.color for t in fig.data}["Achieved"] == T.STATUS["good"][0]
    assert list(fig.layout.yaxis.tickvals) == [long, "bar"]
    assert len(fig.layout.yaxis.ticktext[0]) <= 36 and fig.layout.yaxis.ticktext[0].endswith("\u2026")
