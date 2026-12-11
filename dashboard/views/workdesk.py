"""Work desk: the screen used by the Call desk, District team, Laboratory and Regional emergency centre.

All four roles share this one screen. What each role sees (its inbox) and may do (its actions) comes from the
PermissionPolicy in `ghs.cases`, so there is no role-specific code here.
"""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from ghs.cases import AlertCase, CaseService, LabResult, Role
from ui import (
    BRAND,
    GREEN,
    INK,
    MUTED,
    NEXT_OWNER,
    ORANGE,
    ROLE_META,
    SEVERITY,
    SPREAD,
    TINT,
    VULNERABILITY,
    assessment_inputs,
    callout,
    chip,
    fmt_when,
    ic,
    kpi,
    section,
    signal_icon,
    stage_stepper,
    tile,
    timeline,
    topbar,
)


def human_age(since: datetime) -> str:
    """'5 min ago', '3 h ago' or '2 days ago'."""
    # how long ago the report arrived
    seconds = (datetime.now(timezone.utc) - since).total_seconds()
    if seconds < 3600:
        return f"{max(1, int(seconds // 60))} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    return f"{int(seconds // 86400)} days ago"


def render(service: CaseService, role: Role, actor: str = "", demo: bool = True) -> None:
    """Draw the work desk for one role: header, three numbers, then either the inbox or one open case."""
    info = ROLE_META[role]
    inbox = sorted(service.inbox(role), key=lambda case: case.received_at)      # oldest first: first come, first served
    topbar(info.title, info.blurb, [(info.svg, f"{len(inbox)} waiting for you")], active=role)

    # ---- three numbers: waiting for this role, done by this role, all reports
    everyone = service.cases()
    # count the events in every case that were done by this role
    done_by_role = sum(1 for case in everyone for event in case.events if event.role is role)
    columns = st.columns(3)
    columns[0].markdown(kpi("inbox", "Waiting for you", str(len(inbox)), "cases need your action", "High" if inbox else None, ORANGE), unsafe_allow_html=True)
    columns[1].markdown(kpi("check-circle", "Done by you", str(done_by_role), "actions recorded", None, GREEN), unsafe_allow_html=True)
    columns[2].markdown(kpi("bell", "All reports", str(len(everyone)), "in the system", None, BRAND), unsafe_allow_html=True)

    # ---- message left by the previous action ("Saved: RPT-0001 is now ..."), shown once
    flash = st.session_state.pop("flash", None)
    if flash:
        st.write("")
        callout("check-circle", flash[0], flash[1], "good")

    # ---- nothing in the system yet: offer sample data
    if not everyone:
        st.write("")
        callout("info", "No reports yet", "Reports sent by the community appear here as soon as someone shares a concern "
                "(Public > Report a concern)." + (" To try the screens now, add a few sample reports (no personal data)." if demo else ""))
        if demo and st.button("Add 5 sample reports", type="primary"):
            service.seed_samples()
            st.rerun()
        return

    # ---- either the opened case or the inbox list
    open_key = f"open_{role.name}"                                              # remembers which case this role has open
    # is a case open? Streamlit forgets variables on each click, so the choice is kept in session_state
    case = next((c for c in inbox if c.case_id == st.session_state.get(open_key)), None)
    if case is not None:
        if st.button("← Back to inbox", key=f"back_{role.name}", icon=":material/inbox:"):
            st.session_state.pop(open_key, None)
            st.rerun()
        _case_panel(service, role, case, open_key, actor)
    else:
        st.session_state.pop(open_key, None)                                    # the case left this inbox (someone acted on it)
        _inbox(inbox, role, open_key)

    # ---- read-only list of every case, for context
    with st.expander("See all reports (read only)"):
        rows = "".join(f'<tr><td><b>{c.case_id}</b></td><td>{c.signal_type}</td><td>{c.district}</td>'
                       f'<td>{chip(c.stage.value, MUTED)}</td><td>{human_age(c.received_at)}</td></tr>' for c in everyone)
        st.markdown(f'<div class="card"><table class="queue"><tr><th>Ref</th><th>Report</th><th>District</th><th>Stage</th><th>Received</th></tr>{rows}</table></div>',
                    unsafe_allow_html=True)


def _inbox(inbox: list[AlertCase], role: Role, open_key: str) -> None:
    """The list of cases waiting for this role. Clicking Open remembers the case and reruns the page."""
    section("list", "Your inbox", "Oldest first. Click Open to work on a case." if inbox else "Nothing needs you right now.")
    if not inbox:
        callout("check-circle", "All caught up", "New work will appear here when the previous team has finished its step.", "good")
        return
    for case in inbox:
        with st.container(border=True):
            c_report, c_where, c_stage, c_age, c_open = st.columns([3.2, 2, 1.6, 1.3, 1.1], vertical_alignment="center")
            c_report.markdown(f'<div class="sig">{tile(signal_icon(case.signal_type), TINT, BRAND, 38)}<div><b>{case.signal_type}</b>'
                              f'<div style="color:{MUTED};font-size:.76rem">{case.case_id} · {case.cases} affected</div></div></div>',
                              unsafe_allow_html=True)
            c_where.markdown(f'{case.district} <span style="color:{MUTED}">({case.region})</span>', unsafe_allow_html=True)
            c_stage.markdown(chip(case.stage.value, MUTED), unsafe_allow_html=True)
            c_age.markdown(f'<span style="color:{MUTED};font-size:.85rem">{human_age(case.received_at)}</span>', unsafe_allow_html=True)
            if c_open.button("Open", key=f"open_{role.name}_{case.case_id}", type="primary", width="stretch"):
                st.session_state[open_key] = case.case_id
                st.rerun()


def _case_panel(service: CaseService, role: Role, case: AlertCase, open_key: str, actor: str = "") -> None:
    """One open case: summary, progress, what the community said, history, and the decision form."""
    # ---- summary card
    st.markdown(f'<div class="case-head">{tile(signal_icon(case.signal_type), TINT, BRAND, 56)}'
                f'<div style="flex:1;min-width:220px"><div style="font-weight:900;font-size:1.2rem">{case.signal_type}</div>'
                f'<div style="color:{MUTED}">{case.case_id} · received {fmt_when(case.received_at)}</div>'
                f'<div style="margin-top:6px"><span class="mini">{ic("pin", 13, BRAND)}{case.district}, {case.region}</span>'
                f'<span class="mini">{ic("users", 13, BRAND)}{case.cases} affected</span>'
                f'<span class="mini">{ic("clock", 13, BRAND)}started {case.onset.strftime("%d %b")}</span>'
                f'<span class="mini">{ic("bell", 13, BRAND)}via {case.channel}</span></div></div></div>', unsafe_allow_html=True)
    st.write("")
    stage_stepper(case)
    st.markdown(f'<div class="callout" style="margin-top:10px">{tile("list", TINT, BRAND, 36)}<div><h4>What the community said</h4>'
                f'<p style="font-size:.95rem;color:{INK}">“{case.description}”</p></div></div>', unsafe_allow_html=True)

    # ---- assessments made so far, in plain words
    facts = []
    if case.assessment:
        a = case.assessment
        facts += [f"Seriousness: <b>{SEVERITY[a.severity - 1]}</b>", f"Spread: <b>{SPREAD[a.spread - 1]}</b>",
                  f"Risk to people: <b>{VULNERABILITY[a.vulnerability - 1]}</b>"]
    if case.lab:
        facts.append(f"Lab: <b>{case.lab.value}</b>")
    if facts:
        st.markdown('<div style="margin-top:8px">' + "".join(f'<span class="mini">{f}</span>' for f in facts) + "</div>", unsafe_allow_html=True)

    left, right = st.columns([1, 1.25])
    with left:
        section("clock", "What has happened so far", "", "#E3F2FD", "#1565C0")
        timeline(case)
    with right:
        _decision_form(service, role, case, open_key, actor)


def _decision_form(service: CaseService, role: Role, case: AlertCase, open_key: str, actor: str = "") -> None:
    """Let the role pick one of the actions the policy allows, fill what it needs, and confirm."""
    section("check-circle", "Your decision", "Choose one and add a short note", "#E8F5E9", GREEN)
    # the permission policy decides which actions this role sees
    actions = service.policy.actions_for(role, case)
    if not actions:
        callout("info", "Nothing for you to do here", "This case is waiting for another team.")
        return

    # show friendly labels; look the action up from the chosen label
    labels = {action.label: action for action in actions}
    choice = st.radio("What do you want to do?", list(labels), key=f"act_{case.case_id}_{role.name}")
    action = labels[choice]
    st.caption(action.help)

    # extra inputs only when this action needs them
    assessment = lab = None
    if action.needs_assessment:
        assessment = assessment_inputs(f"as_{case.case_id}_{action.key}", case.assessment)
    if action.needs_lab:
        lab = LabResult(st.radio("Lab result", [r.value for r in LabResult], horizontal=True, key=f"lab_{case.case_id}"))
    note = st.text_area("Note" + (" (required)" if action.requires_note else " (optional)"), key=f"note_{case.case_id}_{action.key}",
                        height=80, max_chars=400, placeholder="Say what you found or decided. Please do not include names or phone numbers.")

    if st.button("Confirm", type="primary", key=f"go_{case.case_id}_{action.key}", icon=":material/check:"):
        try:
            # the service applies the rules and saves; a broken rule raises an error
            updated = service.perform(case.case_id, role, action.key, note, assessment, lab, actor)
        except (ValueError, PermissionError) as error:
            callout("alert", "Could not save", str(error), "warn")             # e.g. a required note is missing
        else:
            st.session_state.pop(open_key, None)                                # close the case view, return to the inbox
            st.session_state["flash"] = (f"Saved: {case.case_id} is now “{updated.stage.value}”",
                                         f"Next, it goes to {NEXT_OWNER[updated.stage]}.")
            st.rerun()
