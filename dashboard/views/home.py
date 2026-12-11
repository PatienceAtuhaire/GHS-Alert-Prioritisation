"""Home page: what the system does, the whole journey of a report, and a door into each screen."""
from __future__ import annotations

import streamlit as st

from ghs.cases import CaseService, Role
from ghs.domain import Stage
from ui import BRAND, GREEN, JOURNEY, MUTED, ORANGE, ROLE_META, TINT, callout, kpi, section, tile, topbar

# One line saying who each screen is for (shown on its card)
WHO_FOR = {Role.COMMUNITY: "Anyone with a health concern", Role.CALL_DESK: "Health workers who triage reports",
           Role.DISTRICT: "District health teams", Role.LAB: "Laboratory staff",
           Role.PHEOC: "Regional emergency centre staff", Role.ANALYST: "Managers and decision makers"}


def render(service: CaseService, pages: dict[Role, st.Page], can_seed: bool = True, user=None) -> None:
    """Draw the Home page.

    `pages` holds only the pages this visitor may open (others show "sign in"). `can_seed` allows the sample-data button (demo mode only).
    """
    topbar("Global Health Security", "GHS Alert Prioritisation Model: find health threats early, rank them fairly, respond on time.",
           [("target", "7-1-7 target"), ("shield", "No personal data stored")])

    # ---- where am I, and what do I do first
    if user is None:
        callout("info", "New here?", "Public: Report a concern or Check my report. Staff: Staff sign in. See How to use.")
    else:
        callout("check-circle", f"Signed in as {user.display_name}",
                f"Your screen is {ROLE_META[user.role].title}. Find it under My work in the top menu.")

    # ---- three headline numbers
    cases = service.cases()
    open_cases = [c for c in cases if c.stage not in (Stage.CLOSED, Stage.DISMISSED)]
    columns = st.columns(3)
    columns[0].markdown(kpi("inbox", "Reports received", str(len(cases)), "from the community", None, BRAND), unsafe_allow_html=True)
    columns[1].markdown(kpi("activity", "Still open", str(len(open_cases)), "being worked on", None, ORANGE), unsafe_allow_html=True)
    columns[2].markdown(kpi("check-circle", "Finished", str(len(cases) - len(open_cases)), "closed or dismissed", None, GREEN), unsafe_allow_html=True)

    # ---- the 7-1-7 target in one line
    st.markdown('<div class="callout">' + tile("clock", TINT, BRAND, 40) +
                '<div><h4>The 7-1-7 target</h4><p><b>7</b> days to detect, <b>1</b> day to notify, <b>7</b> days to respond.</p></div></div>',
                unsafe_allow_html=True)

    # ---- one card per role, two rows of three
    section("users", "Choose where to go", "In the order a report travels")
    # the six steps of the journey, shown as two rows of three cards
    steps = list(JOURNEY)
    for row in (steps[:3], steps[3:]):
        for column, (role, icon, _title, _description) in zip(st.columns(3), row, strict=True):
            with column, st.container(border=True):
                st.markdown(f'<div style="display:flex;gap:10px;align-items:center">{tile(icon, TINT, BRAND, 40)}'
                            f'<div><b>{ROLE_META[role].title}</b><div style="color:{MUTED};font-size:.78rem">{WHO_FOR[role]}</div></div></div>',
                            unsafe_allow_html=True)
                st.caption(ROLE_META[role].blurb)
                # show an Open link only for screens this visitor is allowed to use
                if role in pages:
                    st.page_link(pages[role], label=f"Open {ROLE_META[role].title}", icon=":material/arrow_forward:")
                else:
                    st.caption("Staff only: sign in to open this screen")

    # ---- first-time help: load sample reports so every screen has something to show
    if not cases and can_seed:
        st.write("")
        callout("info", "Want to try it straight away?", "Add five sample reports (no personal data). Then open the Call desk to see them in the inbox.")
        if st.button("Add 5 sample reports", type="primary"):
            service.seed_samples()
            st.rerun()

    if not cases and not can_seed:
        st.write("")
        callout("info", "No reports yet", "The system starts empty. When a community member shares a rumour or concern on "
                "Public > Report a concern, it appears on the call desk and travels through the system from there.")

    st.markdown('<div class="disc">Prototype. Supports, and does not replace, the judgement of health professionals.</div>', unsafe_allow_html=True)
