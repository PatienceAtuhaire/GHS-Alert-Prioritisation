"""Public screens: report a health concern in plain language, then track it with a reference number.

Nothing here asks for a name or phone number, and the service rejects any that are typed into the description.
"""
from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from ghs.cases import CaseService, Role
from ghs.cases.catalog import REGIONS, SETTINGS, SIGNAL_CHOICES
from ghs.domain import PIPELINE, Stage
from ui import BRAND, GREEN, MUTED, SOFT, STAGE_ICON, TINT, callout, fmt_when, section, tile, topbar


def render_report(service: CaseService) -> None:
    """The reporting form, followed (after sending) by the reference number and what happens next."""
    topbar("Report a health concern", "Seen or heard something worrying? Tell us. It takes two minutes.",
           [("bell", "Free"), ("shield", "No names or phone numbers needed")], active=Role.COMMUNITY)

    # ---- point people with an emergency to the right place first
    st.markdown(f'<div class="callout warn">{tile("phone", "#fff", "#EF6C00", 40)}<div><h4>Medical emergency?</h4>'
                f'<p>Call <b>0800-100-066</b> (toll-free), SMS <b>6767</b> or call <b>912</b>, or go to the nearest health facility. '
                f'This form is for reporting suspected outbreaks and community health concerns.</p></div></div>', unsafe_allow_html=True)

    section("bell", "What is happening?", "Choose the closest match and describe it in your own words")
    # a form sends all answers together when the button is pressed, then empties itself
    with st.form("community_report", clear_on_submit=True):
        c1, c2 = st.columns(2)
        kind = c1.selectbox("What did you see or hear about?", [label for label, _ in SIGNAL_CHOICES],
                            help="Pick the closest match. The health team will check the details.")
        affected = c2.number_input("About how many people (or animals) are affected?", 0, 100000, 1, help="A rough estimate is fine.")
        text = st.text_area("Tell us what is happening", height=110, max_chars=800,
                            placeholder="What are the signs? When did it start? Who is affected? Please do not write names or phone numbers.")
        c3, c4 = st.columns(2)
        onset = c3.date_input("When did it start?", value=date.today(), max_value=date.today(),
                              min_value=date.today() - timedelta(days=90),
                              help="Your best guess is fine. Reporting quickly helps us act faster.")
        setting = c4.selectbox("Where did you see or hear it?", SETTINGS)
        section("pin", "Where is it happening?", "So the right district team can respond", "#E3F2FD", "#1565C0")
        c5, c6, c7 = st.columns(3)
        region = c5.selectbox("Region", REGIONS)
        district = c6.text_input("District", placeholder="e.g. Mbarara")
        subcounty = c7.text_input("Sub-county / village (optional)")
        sent = st.form_submit_button("Send report", type="primary", width="stretch")

    # ---- save the report; show a friendly message if the input was not acceptable
    if sent:
        try:
            # the service refuses empty text, future dates, and phone numbers or e-mail addresses
            case = service.submit(signal_type=dict(SIGNAL_CHOICES)[kind], description=text, region=region, district=district,
                                  cases=int(affected), onset=onset, subcounty=subcounty, setting=setting)
        except ValueError as error:                      # e.g. empty description, future date, phone number typed in
            callout("alert", "Please fix this", str(error), "warn")
        else:
            # remember the reference so it can be shown below and pre-filled on the tracking page
            st.session_state["last_ref"] = case.case_id

    # ---- confirmation with the reference number to keep
    reference = st.session_state.get("last_ref")
    if reference:
        st.markdown(f'<div class="callout good">{tile("check-circle", "#fff", GREEN, 44)}<div><h4>Thank you. Your report was received.</h4>'
                    f'<p>Keep this reference to check progress later:</p><div style="margin-top:8px"><span class="refbox">{reference}</span></div></div></div>',
                    unsafe_allow_html=True)
        next_steps = [("phone", "A health worker checks it", "The call desk confirms the report is genuine."),
                      ("pin", "The district team looks into it", "They check on the ground and decide what to do."),
                      ("activity", "A response starts if needed", "Samples, isolation, advice for the community.")]
        st.markdown('<div class="next">' + "".join(f'<div class="n">{tile(icon, TINT, BRAND, 34)}<b>{title}</b>{text_}</div>'
                                                   for icon, title, text_ in next_steps) + "</div>", unsafe_allow_html=True)


def render_track(service: CaseService) -> None:
    """Look up a report by reference number and show which stage it has reached (stages and dates only)."""
    topbar("Check my report", "Type the reference number you received to see where your report is.", [("shield", "No sign-in needed")])
    section("search", "Check progress", "Type the reference you received, for example RPT-0001")
    reference = st.text_input("Reference number", value=st.session_state.get("last_ref", ""), placeholder="RPT-0001",
                              label_visibility="collapsed")
    if not reference.strip():
        return
    try:
        # returns only stages and dates, never internal notes
        result = service.track(reference)
    except KeyError:
        callout("alert", "We could not find that reference", "Please check the number and try again.", "warn")
        return

    # green tick only when the response was completed
    finished = result["stage"] in (Stage.CLOSED, Stage.DISMISSED)
    callout("check-circle" if finished else "clock", result["message"], f'{result["signal"]} · {result["district"]}',
            "good" if result["stage"] is Stage.CLOSED else "")
    reached = {step["stage"]: step["at"] for step in result["steps"]}          # stage -> when it was reached
    html = ""
    for stage in PIPELINE:
        done = stage in reached
        html += (f'<div class="step{" on" if done else ""}">{tile(STAGE_ICON[stage.value], TINT if done else SOFT, BRAND if done else MUTED, 38)}'
                 f'<div class="t">{stage.value}</div><div class="h">{fmt_when(reached[stage]) if done else "not yet"}</div></div>')
    st.markdown(f'<div class="steps">{html}</div>', unsafe_allow_html=True)
