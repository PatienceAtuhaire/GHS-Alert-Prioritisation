"""Icon consistency: one shared icon set, no stray emoji, one icon per role, sensible meanings."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DASH = ROOT / "dashboard"
sys.path[:0] = [str(ROOT), str(DASH)]

import ui  # noqa: E402
from ghs.cases import Role  # noqa: E402

SOURCES = {str(p.relative_to(DASH)): p.read_text(encoding="utf-8") for p in DASH.rglob("*.py")}
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⏱⏰️]")


def literal_icons() -> set[str]:
    """Literal icons."""
    names: set[str] = set()
    for name, src in SOURCES.items():
        if name.startswith("ui"):          # the ui package defines the icons; only screens are checked
            continue
        names |= set(re.findall(r'\b(?:tile|ic|section|kpi|sb_head|callout)\(\s*"([a-z][a-z-]*)"', src))
        # (icon, text) tags passed to topbar(), e.g. [("gauge", "Weighted Risk Score"), ("bell", "12 alerts")]
        names |= {a or b for a, b in re.findall(r'\[\("([a-z][a-z-]*)",|, \("([a-z][a-z-]*)", ', src)}
    return names


def test_every_icon_used_in_pages_exists_in_the_shared_set():
    """Every icon used in pages exists in the shared set."""
    missing = {n for n in literal_icons() if n not in ui.ICONS}
    assert not missing, f"icons not in ui.ICONS: {missing}"


def test_registries_only_use_known_icons():
    """Registries only use known icons."""
    used = set(ui.STAGE_ICON.values()) | set(ui.COMPONENT_ICON.values()) | {m.svg for m in ui.ROLE_META.values()}
    used |= {i for _, i, _, _ in ui.JOURNEY}
    assert used <= set(ui.ICONS), used - set(ui.ICONS)


@pytest.mark.parametrize("name", sorted(SOURCES))
def test_no_emoji_in_dashboard_source(name):
    """No emoji in dashboard source."""
    found = EMOJI.findall(SOURCES[name])
    assert not found, f"{name} still contains emoji {found}; use an icon from ui.ICONS or a Material icon"


def test_material_icons_are_from_the_allowed_list():
    """Material icons are from the allowed list."""
    used = {m for src in SOURCES.values() for m in re.findall(r":material/([a-z_]+):", src)}
    used |= {m.material for m in ui.ROLE_META.values()}
    assert used <= ui.MATERIAL_ICONS, used - ui.MATERIAL_ICONS


def test_each_role_has_its_own_icon_everywhere():
    """Each role has its own icon everywhere."""
    roles = ui.ROLE_META
    assert len({m.svg for m in roles.values()}) == len(roles)
    assert len({m.material for m in roles.values()}) == len(roles)
    for role, icon, _, _ in ui.JOURNEY:
        assert icon == roles[role].svg                      # journey strip uses the same icon as the menu and page header


@pytest.mark.parametrize("text,expected", [
    ("Viral haemorrhagic fever signal", "droplet"),
    ("Suspected cholera", "waves"),
    ("Suspected measles", "thermo"),
    ("Suspected fever outbreak", "thermo"),
    ("Unusual deaths", "alert"),
    ("Suspected anthrax", "paw"),
    ("Other health concern", "activity"),
])
def test_signal_icons_match_their_meaning(text, expected):
    """Signal icons match their meaning."""
    assert ui.signal_icon(text) == expected


def test_lab_and_community_use_meaningful_icons():
    """Lab and community use meaningful icons."""
    assert ui.ROLE_META[Role.LAB].svg == "flask"
    assert ui.ROLE_META[Role.COMMUNITY].svg == "megaphone"
