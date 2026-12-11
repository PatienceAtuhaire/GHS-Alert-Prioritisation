"""Sign-in screen for staff. The public pages (report a concern, check my report) never need it."""
from __future__ import annotations

import streamlit as st

from ghs.accounts import AuthService, User
from ghs.accounts.demo import DEMO_PASSWORD, DEMO_USERS
from ui import ROLE_META, callout, section, topbar


def render(auth: AuthService, demo_mode: bool) -> User | None:
    """Show the form. Returns the user after a successful sign-in (the app then stores it and reloads)."""
    topbar("Staff sign in", "For call desk, district, laboratory, regional centre and command centre staff.",
           [("shield", "Passwords are stored as hashes")])
    section("shield", "Sign in", "Use the account your administrator created for you")
    with st.form("sign_in"):
        username = st.text_input("Username", autocomplete="username")
        password = st.text_input("Password", type="password", autocomplete="current-password")
        sent = st.form_submit_button("Sign in", type="primary")
    # stays None unless the sign-in succeeds
    user = None
    if sent:
        try:
            # returns the user, or None for a wrong username or password
            user = auth.authenticate(username, password)
        # too many wrong attempts: the account is locked for a few minutes
        except PermissionError as error:
            callout("alert", "Account locked for a few minutes", str(error), "warn")
        else:
            if user is None:
                callout("alert", "Could not sign in", "The username or password is not correct.", "warn")
    # a hint about the sample accounts, shown only in Demo mode
    if demo_mode:
        with st.expander("Sample accounts (demonstration mode)"):
            rows = "".join(f"| `{u}` | {ROLE_META[r].title} |\n" for u, _, r in DEMO_USERS)
            st.markdown(f"If the administrator has added the sample accounts, they share the password `{DEMO_PASSWORD}`.\n\n| Username | Role |\n|---|---|\n{rows}")
            st.caption("The administrator adds them from Accounts > Add sample accounts. Leave Demo mode off in real use.")
    return user
