import re
import tomllib
from pathlib import Path

from app.ui import tokens as T

ROOT = Path(__file__).resolve().parents[1]
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text("utf-8"))
HEX = re.compile(r"^#[0-9A-F]{6}$")


def test_all_tokens_are_valid_hex():
    colours = [T.NAVY, T.NAV_ACTIVE, T.NAV_TEXT, T.NAV_LABEL, T.GROUND, T.CARD, T.CARD_BORDER,
               T.TEXT, T.TEXT_2, T.TRACK, T.GRID, T.ACCENT, T.ACCENT_LINK, *T.SERIES,
               *T.BOARD_COLOURS.values(), *T.BREACH_LIGHT, T.NEUTRAL_LIGHT,
               *[c for trio in T.STATUS.values() for c in trio]]
    assert all(HEX.match(c) for c in colours)


def test_status_meanings_follow_the_spec():
    assert set(T.STATUS) == {"good", "warning", "breach", "critical", "info", "neutral", "ai"}
    assert T.STATUS["good"] == ("#16A34A", "#DCFCE7", "#166534")
    assert T.STATUS["critical"][1:] == ("#DC2626", "#FFFFFF")


def test_series_order_and_status_colours_are_not_series_colours():
    assert T.SERIES == ("#2563EB", "#0D9488", "#7C3AED", "#60A5FA", "#94A3B8")
    # warning/breach/good solids never double as series colours (one meaning per colour)
    assert not {T.STATUS[k][0] for k in ("good", "warning", "breach")} & set(T.SERIES)


def test_streamlit_theme_mirrors_tokens():
    theme = CONFIG["theme"]
    assert theme["primaryColor"].upper() == T.ACCENT
    assert theme["backgroundColor"].upper() == T.GROUND
    assert theme["secondaryBackgroundColor"].upper() == T.CARD
    assert theme["textColor"].upper() == T.TEXT
    assert theme["borderColor"].upper() == T.CARD_BORDER
    assert theme["baseRadius"] == f"{T.RADIUS_PX}px"
    side = theme["sidebar"]
    assert side["backgroundColor"].upper() == T.NAVY
    assert side["secondaryBackgroundColor"].upper() == T.NAV_ACTIVE
    assert side["textColor"].upper() == T.NAV_TEXT


def test_font_is_bundled_locally_and_licensed():
    faces = CONFIG["theme"]["fontFaces"]
    assert sorted(f["weight"] for f in faces) == list(T.FONT_WEIGHTS)
    for face in faces:
        assert face["family"] == T.FONT_FAMILY
        assert not face["url"].startswith(("http:", "https:", "//"))  # works offline
        assert (ROOT / face["url"].replace("app/static", "app/static", 1)).is_file()
    assert CONFIG["server"]["enableStaticServing"] is True
    assert "SIL Open Font License" in (ROOT / "app/static/fonts/OFL.txt").read_text("utf-8")
    assert "system-ui" in CONFIG["theme"]["font"]


def test_plotly_is_a_declared_dependency():
    assert "plotly" in (ROOT / "requirements.txt").read_text("utf-8")
    assert "plotly" in (ROOT / "pyproject.toml").read_text("utf-8")


def test_app_is_served_to_this_computer_only():
    assert CONFIG["server"]["address"] == "localhost"
