"""The dashboard's design system. Screens import everything they need from here (`from ui import ...`).

theme.py      colours and priority styles          icons.py    the icon set and icon helpers
styles.py     all CSS                              roles.py    wording for roles, steps and ratings
widgets.py    badges, KPI cards, headers, charts   case_view.py  journey strip, stepper, timeline, assessment inputs
"""
from .case_view import assessment_inputs, case_label, fmt_when, journey, stage_stepper, timeline
from .icons import COMPONENT_HELP, COMPONENT_ICON, ICONS, MATERIAL_ICONS, STAGE_HELP, STAGE_ICON, ic, signal_icon, tile
from .roles import ACTION_VERB, JOURNEY, NEXT_OWNER, ROLE_META, SEVERITY, SPREAD, VULNERABILITY, RoleInfo
from .styles import inject_css
from .theme import AMBER, BAR_COL, BRAND, BRAND_DARK, CRIT, DELAY_PLAIN, GREEN, INK, LINE, MUTED, ORANGE, PAGE, PRI, SOFT, TINT, TINT_LINE
from .widgets import badge, callout, chip, kpi, plot, section, topbar

__all__ = [
    "ACTION_VERB", "AMBER", "BAR_COL", "BRAND", "BRAND_DARK", "COMPONENT_HELP", "COMPONENT_ICON", "CRIT", "DELAY_PLAIN", "GREEN",
    "ICONS", "INK", "JOURNEY", "LINE", "MATERIAL_ICONS", "MUTED", "NEXT_OWNER", "ORANGE", "PAGE", "PRI", "ROLE_META", "RoleInfo",
    "SEVERITY", "SOFT", "SPREAD", "STAGE_HELP", "STAGE_ICON", "TINT", "TINT_LINE", "VULNERABILITY", "assessment_inputs", "badge",
    "callout", "case_label", "chip", "fmt_when", "ic", "inject_css", "journey", "kpi", "plot", "section", "signal_icon",
    "stage_stepper", "tile", "timeline", "topbar",
]
