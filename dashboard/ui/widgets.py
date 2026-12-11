"""Small reusable pieces of page: headings, KPI cards, badges, message boxes and the page header.

Most of these return an HTML string (so they can be combined inside one table or card); `section`, `callout` and
`topbar` draw straight onto the page.
"""
from __future__ import annotations

from collections.abc import Iterable

import plotly.graph_objects as go
import streamlit as st

from ghs.cases import Role

from . import theme as t
from .icons import ic, tile


def badge(level: str) -> str:
    """Coloured pill for a priority level, e.g. a red 'Critical' with a warning icon."""
    # each priority level has its own colours and icon (see theme.py)
    colour, bg, border, icon, _ = t.PRI[level]
    return (f'<span class="badge" style="background:{bg};color:{colour};border:1px solid {border}">'
            f'{ic(icon, 13, colour, 2.6)}{level}</span>')


def chip(text: str, color: str) -> str:
    """Small outlined label in the given colour (used for stages and statuses)."""
    return f'<span class="chip" style="color:{color};border-color:{color}33;background:{color}12">{text}</span>'


def section(icon: str, title: str, sub: str = "", bg: str = t.TINT, fg: str = t.BRAND) -> None:
    """Section heading: an icon tile, a bold title and a grey one-line explanation."""
    st.markdown(f'<div class="sec">{tile(icon, bg, fg, 42)}<div><div class="sec-t">{title}</div>'
                f'<div class="sec-s">{sub}</div></div></div>', unsafe_allow_html=True)


def kpi(icon: str, label: str, value: str, sub: str, level: str | None = None, accent: str = t.BRAND) -> str:
    """One headline number. Pass `level` ('Critical', 'High', ...) to tint the card in that priority's colour."""
    # a priority level tints the whole card
    if level:
        colour, bg, border, _, _ = t.PRI[level]
        return (f'<div class="kpi" style="background:{bg};border-color:{border}">{tile(icon, "#fff", colour)}'
                f'<div><div class="kl" style="color:{colour}">{label}</div><div class="kv" style="color:{colour}">{value}</div>'
                f'<div class="ks">{sub}</div></div></div>')
    return (f'<div class="kpi">{tile(icon, accent + "14", accent)}<div><div class="kl">{label}</div>'
            f'<div class="kv">{value}</div><div class="ks">{sub}</div></div></div>')


def callout(icon: str, title: str, text: str, kind: str = "") -> None:
    """Message box. kind: '' (information), 'good' (success, green) or 'warn' (needs attention, orange)."""
    colour = t.GREEN if kind == "good" else t.ORANGE if kind == "warn" else t.BRAND
    st.markdown(f'<div class="callout {kind}">{tile(icon, "#fff", colour, 40)}<div><h4>{title}</h4><p>{text}</p></div></div>',
                unsafe_allow_html=True)


def topbar(title: str, subtitle: str, tags: Iterable[tuple[str, str]] = (), active: Role | None = None) -> None:
    """Page header banner. `tags` are (icon, text) pills on the right.

    If `active` is given, the compact "you are here" journey strip is drawn underneath for that role.
    """
    right = "".join(f'<span class="tag">{ic(i, 14, "#fff")}{text}</span>' for i, text in tags)
    st.markdown(f'<div class="topbar"><div class="logo">{ic("shield", 30, t.BRAND, 2.2)}</div><div><h1>{title}</h1><p>{subtitle}</p></div>'
                f'<div class="right">{right}</div></div><div class="stripe"></div>', unsafe_allow_html=True)
    if active is not None:
        # imported here to avoid a circular import
        from .case_view import journey  # imported here to avoid a circular import
        journey(active, compact=True)


def plot(fig: go.Figure, h: int = 320) -> go.Figure:
    """Apply the shared chart look (transparent background, brand fonts and grid colours)."""
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Nunito, Segoe UI, sans-serif", color=t.INK, size=12), legend=dict(orientation="h", y=-0.18))
    fig.update_xaxes(gridcolor=t.LINE, zeroline=False)
    fig.update_yaxes(gridcolor=t.LINE, zeroline=False)
    return fig
