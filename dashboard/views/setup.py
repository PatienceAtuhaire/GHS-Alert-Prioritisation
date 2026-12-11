"""First-run setup: the very first account is always the administrator."""
from __future__ import annotations

import streamlit as st

from ghs.accounts import MIN_LENGTH, AuthService, User
from ui import callout, section, topbar


def render(auth: AuthService) -> User | None:
    """Show the setup form. Returns the new administrator once created (the app then signs them in)."""
    topbar("Welcome: first-time setup", "Create the administrator account. You will use it to add everyone else.",
           [("shield", "Shown only until the first account exists")])
    callout("info", "Step 1 of 2", "The administrator creates and manages all other staff accounts. Step 2 happens after you sign in: add the call desk, district, laboratory, regional centre and command centre accounts.")
    section("shield", "Create the administrator", f"Choose a strong password of at least {MIN_LENGTH} characters")
    with st.form("setup"):
        username = st.text_input("Username", help="3-32 characters: letters, numbers, dot, dash or underscore", autocomplete="username")
        name = st.text_input("Full name")
        password = st.text_input("Password", type="password", autocomplete="new-password")
        again = st.text_input("Repeat password", type="password", autocomplete="new-password")
        sent = st.form_submit_button("Create administrator", type="primary")
    if sent:
        # check the two typed passwords match before creating anything
        if password != again:
            callout("alert", "Passwords do not match", "Type the same password twice.", "warn")
        else:
            try:
                # works only while no account exists yet
                return auth.create_first_admin(username, name, password)
            except (ValueError, PermissionError) as error:
                callout("alert", "Could not create the account", str(error), "warn")
    return None
