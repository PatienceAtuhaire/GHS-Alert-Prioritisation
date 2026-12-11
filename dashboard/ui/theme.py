"""Colours used everywhere in the dashboard.

Design rule: teal is the brand colour. Red, orange, amber and green are reserved for meaning
(priority level, pass/fail), so a red thing on screen always means "pay attention".
"""
from __future__ import annotations

# ---- brand colours (teal) and neutrals
BRAND = "#0E6B6B"          # buttons, links, active tabs, icon tiles
BRAND_DARK = "#094B4F"     # darker end of the page-header gradient
TINT = "#E0F2F1"           # pale teal behind icons and highlighted items
TINT_LINE = "#A9D4D1"      # border that goes with TINT
INK = "#16292B"            # main text
MUTED = "#566B6D"          # secondary text
LINE = "#D6E4E3"           # borders and dividers
SOFT = "#E8F1F0"           # very light grey-teal (chips, empty bars)
PAGE = "#F5F9F9"           # page background

# ---- meaning colours (never used for decoration)
CRIT = "#C62828"           # red: Critical, failed target
ORANGE = "#EF6C00"         # High priority, late
AMBER = "#F9A825"          # Moderate priority, notices
GREEN = "#2E7D32"          # Low priority, target met

# Priority level -> (text colour, background tint, border, icon name, plain-language meaning)
PRI = {
    "Critical": (CRIT, "#FDECEA", "#F3B9B5", "alert", "Act now"),
    "High": (ORANGE, "#FFF3E0", "#FFD3A1", "arrow-up", "Review soon"),
    "Moderate": ("#8A6100", "#FFF8E1", "#FFE08A", "minus", "Keep watching"),
    "Low": (GREEN, "#E8F5E9", "#B9DDBB", "check", "Routine"),
}

# Bar colour per priority level in charts
BAR_COL = {"Critical": CRIT, "High": ORANGE, "Moderate": AMBER, "Low": GREEN}

# 7-1-7 bottleneck name (from the model) -> (plain wording shown to users, colour)
DELAY_PLAIN = {
    "None - all targets met": ("On track", GREEN),
    "Detection": ("Found late", ORANGE),
    "Notification": ("Reported late", ORANGE),
    "Response": ("Response late", ORANGE),
    "Multiple intervals": ("Several delays", CRIT),
    "Response pending": ("Response pending", MUTED),
}
