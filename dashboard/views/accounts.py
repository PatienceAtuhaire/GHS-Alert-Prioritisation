"""Accounts screen (administrators only): see who has an account and create new ones."""
from __future__ import annotations

import streamlit as st

from ghs.accounts import MIN_LENGTH, AuthService, User
from ghs.accounts.demo import DEMO_PASSWORD, add_demo_users
from ghs.cases import Role
from ui import ROLE_META, callout, section, topbar

ASSIGNABLE = [Role.CALL_DESK, Role.DISTRICT, Role.LAB, Role.PHEOC, Role.ANALYST, Role.ADMIN]


def render(auth: AuthService, admin: User, demo_mode: bool) -> None:
    """Draw the accounts screen for the signed-in administrator."""
    topbar("Accounts", "Create staff accounts and see who can sign in.", [("shield", "Administrator only")], active=Role.ADMIN)
    # only an administrator can list accounts; anyone else would get a PermissionError
    users = auth.list_users(admin)
    # a one-time message left by the previous action (shown once, then removed)
    flash = st.session_state.pop("account_flash", None)
    if flash:
        callout("check-circle", "Account created", flash)
    # only the administrator exists so far: remind them to add the team
    if len(users) == 1:
        callout("info", "Step 2 of 2: add your team", "Create one account for each person: call desk, district, laboratory, regional centre and command centre.")

    section("users", "Create an account", "Each person gets one role and one screen")
    # a form sends all its fields together when the button is pressed
    with st.form("new_account", clear_on_submit=True):
        left, right = st.columns(2)
        username = left.text_input("Username", help="3-32 characters: letters, numbers, dot, dash or underscore")
        name = right.text_input("Full name")
        role = left.selectbox("Role", ASSIGNABLE, format_func=lambda r: ROLE_META[r].title)
        password = right.text_input("Temporary password", type="password", help=f"At least {MIN_LENGTH} characters")
        sent = st.form_submit_button("Create account", type="primary")
    if sent:
        try:
            # the service checks the rules (username, role, password length)
            created = auth.create_account(admin, username, name, role, password)
        except (ValueError, PermissionError) as error:
            callout("alert", "Could not create the account", str(error), "warn")
        else:
            st.session_state["account_flash"] = f"{created.display_name} ({created.username}) can now sign in as {ROLE_META[created.role].title}."
            st.rerun()

    section("shield", "Existing accounts", f"{len(users)} in total")
    # a table of every account (passwords are never shown, only hashed in the database)
    st.dataframe([{"Username": u.username, "Name": u.display_name, "Role": ROLE_META[u.role].title} for u in users],
                 hide_index=True, width="stretch")

    # the sample-accounts button exists only when Demo mode is on
    if demo_mode:
        with st.expander("Demonstration mode: add sample accounts"):
            st.write(f"Adds the missing sample accounts (call desk, district, laboratory, regional centre, command centre). Their password is `{DEMO_PASSWORD}`. Real deployments turn this off.")
            if st.button("Add sample accounts"):
                st.session_state["account_flash"] = f"{add_demo_users(auth, admin)} sample accounts added."
                st.rerun()
