"""How-to page: a plain, step-by-step guide so a first-time visitor knows where to start."""
from __future__ import annotations

import streamlit as st

from ui import callout, section, topbar

PUBLIC_STEPS = ["Open **Report a concern** in the top menu and describe what you saw (no names or phone numbers).",
                "Copy the reference number you are given.",
                "Later, open **Check my report** and enter that number to see which stage it has reached."]
STAFF_STEPS = ["The **administrator** is created first, on the first-time setup screen, and then adds every other staff account.",
               "Open **Staff sign in** in the top menu and sign in with the account you were given.",
               "You land on **your own work screen**. The number in brackets is how many cases are waiting for you.",
               "Open a case, read it, and take the next step (verify, escalate, respond or close). Each step is recorded.",
               "Analysts see the **Command centre**: ranked queue, 7-1-7 timeliness and score explanations.",
               "Use **Sign out** (top right of the menu) when you finish."]


def render() -> None:
    """Draw the guide."""
    topbar("How to use this app", "Find your way around in a minute.", [("target", "7-1-7 target")])
    # two columns: one guide for the public, one for staff
    left, right = st.columns(2)
    with left, st.container(border=True):
        section("users", "I am a member of the public", "No account needed")
        for i, step in enumerate(PUBLIC_STEPS, 1):
            st.markdown(f"**{i}.** {step}")
    with right, st.container(border=True):
        section("shield", "I am health staff", "Account needed")
        for i, step in enumerate(STAFF_STEPS, 1):
            st.markdown(f"**{i}.** {step}")
    callout("info", "Try it end to end", "Sign in as the call desk (the sample account in Demo mode), open a case and verify it. Then sign out, sign in as the district user and continue the same case.")
