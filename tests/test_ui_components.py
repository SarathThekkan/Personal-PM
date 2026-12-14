import re

from app import domain
from app.ui import components as C
from app.ui import tokens as T

ALL_STATUSES = {
    *domain.PROJECT_STATUSES, *domain.BOARD_STATUSES, *domain.VERIFICATION_STATUSES,
    *domain.MILESTONE_STATUSES, *domain.PRIORITIES,
}


def test_every_domain_status_has_a_style():
    missing = ALL_STATUSES - set(C.STATUS_STYLE)
    assert not missing, f"no chip style for: {sorted(missing)}"
    assert set(C.STATUS_STYLE.values()) <= set(T.STATUS)


def test_status_meanings():
    assert C.status_key("Blocked") == "breach" and C.status_key("Done") == "good"
    assert C.status_key("Active") == "info" and C.status_key("Paused") == "neutral"
    assert C.status_key("Critical") == "critical"
    assert C.status_key("something new") == "neutral"  # unmapped words fall back safely


def test_unknown_renders_dash_not_zero():
    assert C.status_chip_html(None) == C.DASH and C.status_chip_html("  ") == C.DASH
    assert C.display(None) == C.DASH and C.display("") == C.DASH
    assert C.display(0) == "0"  # a real zero stays a zero
    tile = C.kpi_html(C.Kpi("Time logged", None, context="2 sessions without duration"))
    assert f">{C.DASH}<" in tile and ">0<" not in tile


def test_text_is_html_escaped():
    chip = C.status_chip_html("<script>alert(1)</script>")
    assert "<script>" not in chip and "&lt;script&gt;" in chip
    assert "<b>" not in C.kpi_html(C.Kpi("<b>x</b>", "<i>1</i>", context="<u>c</u>"))
    assert "<img" not in C.page_header_html("<img src=x>", "<img>", ["<img>"])
    assert "<img" not in C.legend_html([("<img>", "#fff")])
    assert "<img" not in C.empty_state_html("<img>")


def test_chip_uses_token_colours():
    html = C.status_chip_html("Done")
    _solid, bg, fg = T.STATUS["good"]
    assert bg in html and fg in html


def test_kpi_shows_one_extra_element():
    ctx = C.kpi_html(C.Kpi("A", 5, context="note", chip="Done", progress=(50, 60)))
    assert "pm-bar" in ctx and "note" not in ctx and "pm-chip" not in ctx  # progress wins
    chip = C.kpi_html(C.Kpi("A", 5, context="note", chip="Done"))
    assert "pm-chip" in chip and "note" not in chip
    assert "note" in C.kpi_html(C.Kpi("A", 5, context="note"))


def test_delta_colours_and_sign():
    down = C.kpi_html(C.Kpi("Progress", "45%", progress=(45, 50), delta=-4.8))
    assert "pm-delta--breach" in down and "\u22124.8 pts" in down
    up = C.kpi_html(C.Kpi("Progress", "55%", progress=(55, 50), delta=5))
    assert "pm-delta--good" in up and "+5 pts" in up


def test_progress_bar_clamps_and_handles_unknown():
    assert "width:100%" in C.progress_bar_html(150)
    assert "width:0%" in C.progress_bar_html(-5)
    assert "pm-bar-fill" not in C.progress_bar_html(None)  # unknown: empty track
    assert C.progress_bar_html(40, plan=60, target=80).count("pm-bar-mark") == 2


def test_kpi_strip_and_legend():
    strip = C.kpi_strip_html([C.Kpi("a", 1), C.Kpi("b", 2)])
    assert strip.count('class="pm-kpi"') == 2
    assert 'class="pm-swatch--line' not in C.legend_html([("x", T.ACTUAL)])
    assert "pm-swatch--dashed" in C.legend_html([("Forecast", T.FORECAST)], kind="dashed")


def test_stylesheet_is_small_prefixed_and_uses_variables():
    css = C.CSS_PATH.read_text("utf-8")
    assert len(css.splitlines()) < 150
    assert not re.search(r"#[0-9a-fA-F]{6}", css), "colours belong in tokens.py"
    classes = set(re.findall(r"(?<![\w.])\.([a-z][\w-]*)", css))
    assert all(c.startswith("pm-") for c in classes)
    assert "--pm-accent:" + T.ACCENT in C.css_text()


def test_components_render_in_streamlit():
    from streamlit.testing.v1 import AppTest
    script = '''
from app.ui import components as C
C.page_header("Portfolio", "sub", ["Active"])
C.kpi_strip([C.Kpi("Active", 3), C.Kpi("Time", None, context="unknown")])
with C.card("Card title"):
    C.status_chip("Done")
    C.legend([("Actual", "#2563EB")])
    C.empty_state("No data yet")
'''
    at = AppTest.from_string(script, default_timeout=30).run()
    assert not at.exception, at.exception


def test_table_html_keeps_prepared_cells():
    html = C.table_html(["Name", "<b>H</b>"], [[C.display("<i>x</i>"), C.status_chip_html("Done")]])
    assert "&lt;i&gt;x&lt;/i&gt;" in html and "&lt;b&gt;H" in html and "pm-chip" in html
