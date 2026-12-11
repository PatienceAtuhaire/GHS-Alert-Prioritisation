"""Pieces for showing and working on one case: the journey strip, progress stepper, history timeline and assessment inputs."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

import streamlit as st

from ghs.cases import AlertCase, Assessment, Role
from ghs.domain import PIPELINE, Stage

from . import theme as t
from .icons import STAGE_ICON, tile
from .roles import ACTION_VERB, JOURNEY, SEVERITY, SPREAD, VULNERABILITY


def fmt_when(moment: datetime) -> str:
    """Date and time in the user's local time zone, e.g. '10 Dec 2026, 01:28'."""
    return moment.astimezone().strftime("%d %b %Y, %H:%M")


def case_label(case: AlertCase) -> str:
    """One-line name for a case, used in pick-lists."""
    return f"{case.case_id} · {case.signal_type} · {case.district}"


def journey(active: Role | None = None, compact: bool = False) -> None:
    """The whole process as a row of six steps. The active role's step is highlighted with 'YOU ARE HERE'."""
    cards = "".join(
        f'<div class="j{" on you" if role is active else ""}">'
        f'{tile(icon, "#fff" if role is active else t.TINT, t.BRAND, 30)}<b>{title}</b><span class="s">{desc}</span></div>'
        for role, icon, title, desc in JOURNEY)
    st.markdown(f'<div class="{"jr compact" if compact else "jr"}">{cards}</div>', unsafe_allow_html=True)


def stage_stepper(case: AlertCase) -> None:
    """Progress of one case through the stages: done, current (outlined) or not yet."""
    # stages this case has already been through
    reached = {Stage.RECEIVED} | {event.to_stage for event in case.events}
    html = ""
    # draw one box per stage along the normal route
    for stage in PIPELINE:
        done = stage in reached
        current = stage is case.stage
        status = "current" if current else ("done" if done else "not yet")
        html += (f'<div class="step{" on" if done else ""}" style="{f"outline:2px solid {t.BRAND}" if current else ""}">'
                 f'{tile(STAGE_ICON[stage.value], t.TINT if done else t.SOFT, t.BRAND if done else t.MUTED, 34)}'
                 f'<div class="t">{stage.value}</div><div class="h">{status}</div></div>')
    st.markdown(f'<div class="steps">{html}</div>', unsafe_allow_html=True)


def timeline(case: AlertCase, show_notes: bool = True) -> None:
    """Vertical history of a case: when it arrived and every action taken, who took it, and their note."""
    # the first entry is always the arrival of the report
    items = [f'<div class="ev"><span class="dot">{tile("inbox", t.TINT, t.BRAND, 30)}</span><div class="who">Report received</div>'
             f'<div class="when">{fmt_when(case.received_at)} · via {case.channel}</div></div>']
    # then one entry per action taken, in order
    for event in case.events:
        icon = STAGE_ICON.get(event.to_stage.value, "search")
        note = f'<div class="note">{event.note}</div>' if (show_notes and event.note) else ""
        items.append(f'<div class="ev"><span class="dot">{tile(icon, t.TINT, t.BRAND, 30)}</span>'
                     f'<div class="who">{ACTION_VERB.get(event.action, event.action)}</div>'
                     f'<div class="when">{event.role.value} · {fmt_when(event.at)}</div>{note}</div>')
    st.markdown(f'<div class="tl">{"".join(items)}</div>', unsafe_allow_html=True)


def assessment_inputs(key: str, current: Assessment | None = None) -> Assessment:
    """Three plain-word sliders (seriousness, spread, who is at risk) that become the model's 1-5 ratings."""
    def pick(label: str, scale: Sequence[str], help_text: str, rating: int | None) -> int:
        """One slider with plain words; returns the matching 1-5 rating."""
        start = scale[(rating or 3) - 1]                     # default to the middle word
        chosen = st.select_slider(label, options=list(scale), value=start, key=f"{key}_{label}", help=help_text)
        return scale.index(chosen) + 1                       # word -> rating 1-5

    columns = st.columns(3)
    with columns[0]:
        severity = pick("How serious is it?", SEVERITY, "How severe are the signs: mild illness up to deaths.",
                        current.severity if current else None)
    with columns[1]:
        spread = pick("Could it spread?", SPREAD, "How easily could it pass to other people or villages.",
                      current.spread if current else None)
    with columns[2]:
        vulnerability = pick("Who is at risk?", VULNERABILITY,
                             "Children, crowded places, poor water or no nearby clinic make this higher.",
                             current.vulnerability if current else None)
    return Assessment(severity, spread, vulnerability)
