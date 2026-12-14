"""Single source of UI colours and type (UI spec section 2). Mirrored in .streamlit/config.toml;
a test keeps the two in step. No other module may hard-code colours."""
from __future__ import annotations

# 2.1 Surfaces and text
NAVY = "#0F2747"
NAV_ACTIVE = "#1D3D69"
NAV_TEXT = "#C9D6EA"
NAV_LABEL = "#8FA3C0"
GROUND = "#F2F4F8"
CARD = "#FFFFFF"
CARD_BORDER = "#E3E8EF"
TEXT = "#172033"
TEXT_2 = "#5B6475"
TRACK = "#E8ECF2"
GRID = "#EEF1F5"
STICKY = "#FDE047"  # the sticky-note button
STICKY_BORDER = "#EAB308"
ACCENT = "#2563EB"
ACCENT_LINK = "#1D4ED8"
RADIUS_PX = 12

# 2.2 Status: name -> (solid, chip background, chip text)
STATUS = {
    "good": ("#16A34A", "#DCFCE7", "#166534"),
    "warning": ("#D97706", "#FEF3C7", "#92400E"),
    "breach": ("#DC2626", "#FEE2E2", "#991B1B"),
    "critical": ("#DC2626", "#DC2626", "#FFFFFF"),
    "info": ("#2563EB", "#DBEAFE", "#1E40AF"),
    "neutral": ("#94A3B8", "#E2E8F0", "#334155"),
    "ai": ("#7C3AED", "#EDE9FE", "#5B21B6"),
}
BREACH_LIGHT = ("#FECACA", "#991B1B")  # risk 10-16, resource load > 100 %
NEUTRAL_LIGHT = "#F1F5F9"  # resource load < 60 %

# 2.3 Chart series, always in this order
SERIES = ("#2563EB", "#0D9488", "#7C3AED", "#60A5FA", "#94A3B8")
PLANNED = "#94A3B8"
ACTUAL = "#2563EB"
FORECAST = ACTUAL  # drawn dashed
CUTOFF = STATUS["breach"][0]  # today / cut-off / data date: red dashed vertical line
TARGET_MARKER = TEXT
BOARD_COLOURS = {  # Action board statuses, same on the board and in charts
    "Backlog": "#94A3B8", "Next": "#60A5FA", "In progress": "#2563EB",
    "Blocked": "#DC2626", "Done": "#16A34A",
}

# 2.4 Type
FONT_FAMILY = "Inter"
FONT_FALLBACK = "system-ui, sans-serif"
FONT_WEIGHTS = (400, 500, 600, 700)
SIZE = {"title": 26, "kpi": 28, "card_title": 15, "body": 13, "label": 12}
