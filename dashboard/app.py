"""GHS Alert Prioritisation Model: the app's entry point.

Run with:  streamlit run dashboard/app.py

This file only builds the navigation menu and decides which screen belongs to which menu entry.
The rules live in the `ghs` package and each screen lives in `dashboard/views/`.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Make `ghs` (project root) and `ui` / `views` (this folder) importable no matter where Streamlit is started from.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import os  # noqa: E402

import streamlit as st  # noqa: E402

from ghs.accounts import AuthService, SqliteUserRepository  # noqa: E402
from ghs.cases import CaseService, JsonCaseRepository, Role, SqliteCaseRepository  # noqa: E402
from ghs.governance import AuditLog  # noqa: E402
from ui import ROLE_META, inject_css  # noqa: E402
from views import accounts, command, community, guide, home, login, setup, workdesk  # noqa: E402

st.set_page_config(page_title="GHS Alert Prioritisation Model", page_icon=":material/shield:", layout="wide")
inject_css()

DB = Path(os.environ.get("GHS_DB") or ROOT / "data" / "ghs.db")      # cases and accounts live in this one database file (GHS_DB overrides)
_DEMO_DEFAULT = os.environ.get("GHS_DEMO_MODE", "0") == "1"        # open mode by default: starts empty, runs on community reports
if os.environ.get("GHS_LOCK_MODE") == "1":                          # a real deployment can lock the mode so visitors cannot switch it
    DEMO_MODE = _DEMO_DEFAULT
else:
    with st.sidebar:                                                # one switch, on every page, for easy learning
        DEMO_MODE = st.toggle("Demonstration mode", value=_DEMO_DEFAULT, key="demo_mode",
                              help="Off (open mode): the system starts empty and runs only on community reports. "
                                   "On: adds sample accounts, sample reports and the demo alert data so every screen has something to show.")
        st.caption("**Demonstration mode** adds sample accounts and data for learning." if DEMO_MODE
                   else "**Open mode**: only real community reports. Switch on demonstration mode to explore with sample data.")
        st.caption("Switching changes what is offered, not what is stored: reports already saved stay saved.")


@st.cache_resource
def get_services() -> tuple[CaseService, AuthService]:
    """Build the shared services once: cases in SQLite, accounts in SQLite, actions in the audit log."""
    cases = SqliteCaseRepository(DB)
    legacy = ROOT / "data" / "cases.json"                          # older versions kept cases in a JSON file: import them once
    if legacy.exists() and not cases.all():
        for case in JsonCaseRepository(legacy).all():
            cases.save(case)
    auth = AuthService(SqliteUserRepository(DB))
    return CaseService(cases, audit=AuditLog(str(ROOT / "data" / "audit_log.jsonl"))), auth


service, auth = get_services()
user = st.session_state.get("user")                                  # the signed-in staff member, or None

# ---- first run: until an administrator exists, the only screen is setup
if not auth.has_users():
    def _setup_page() -> None:
        """Create the first (administrator) account, then sign that person in."""
        created = setup.render(auth)
        if created:
            st.session_state["user"] = created
            st.session_state["go_work"] = True
            st.rerun()
    st.navigation([st.Page(_setup_page, title="First-time setup", icon=":material/admin_panel_settings:", url_path="setup")], position="hidden").run()
    st.stop()


def _waiting(role: Role) -> str:
    """' (3)' when the role has 3 cases waiting, otherwise nothing. Shown next to the menu entry."""
    count = len(service.inbox(role))
    return f" ({count})" if count else ""


def _icon(role: Role) -> str:
    """Menu icon for a role, taken from the shared role table so it matches the rest of the app."""
    return f":material/{ROLE_META[role].material}:"


def _desk_page(role: Role):
    """Build the page function for one role's work desk (all four desks share the same screen)."""
    def page() -> None:
        """Draw this role's work desk."""
        workdesk.render(service, role, actor=user.username if user else "", demo=DEMO_MODE)
    page.__name__ = f"desk_{role.name.lower()}"      # Streamlit needs a unique function name per page
    return page


def _sign_in_page() -> None:
    """Show the sign-in form; on success remember the user and open their work screen."""
    signed_in = login.render(auth, DEMO_MODE)
    if signed_in:
        st.session_state["user"] = signed_in
        st.session_state["go_work"] = True
        st.rerun()


def _sign_out_page() -> None:
    """Forget the user and return to Home."""
    st.session_state.pop("user", None)
    st.rerun()


# ---- the work screens; a signed-in person gets only their own
desk_titles = {Role.CALL_DESK: ("Call desk", "call-desk"), Role.DISTRICT: ("District team", "district"),
               Role.LAB: ("Laboratory", "laboratory"), Role.PHEOC: ("Regional centre", "regional-centre")}
work_pages: dict[Role, st.Page] = {}
if user and user.role in desk_titles:
    title, path = desk_titles[user.role]
    work_pages[user.role] = st.Page(_desk_page(user.role), title=title + _waiting(user.role), icon=_icon(user.role), url_path=path)
elif user and user.role is Role.ADMIN:
    work_pages[Role.ADMIN] = st.Page(lambda: accounts.render(auth, user, DEMO_MODE), title="Accounts", icon=_icon(Role.ADMIN), url_path="accounts")
elif user and user.role is Role.ANALYST:
    work_pages[Role.ANALYST] = st.Page(lambda: command.render(service, demo=DEMO_MODE), title="Command centre", icon=_icon(Role.ANALYST),
                                       url_path="command-centre")

# ---- public pages (no account needed)
report = st.Page(lambda: community.render_report(service), title="Report a concern", icon=_icon(Role.COMMUNITY), url_path="report")
track = st.Page(lambda: community.render_track(service), title="Check my report", icon=":material/travel_explore:", url_path="track")

# ---- Home links to the pages this visitor may open
pages_by_role = {Role.COMMUNITY: report, **work_pages}
home_page = st.Page(lambda: home.render(service, pages_by_role, can_seed=DEMO_MODE and user is not None, user=user), title="Home",
                    icon=":material/home:", url_path="home", default=True)

# ---- the grouped top menu
guide_page = st.Page(guide.render, title="How to use", icon=":material/help:", url_path="how-to-use")
menu: dict[str, list[st.Page]] = {"Start": [home_page, guide_page], "Public": [report, track]}
if user:
    menu["My work"] = list(work_pages.values())
    menu["Account"] = [st.Page(_sign_out_page, title=f"Sign out ({user.display_name})", icon=":material/logout:", url_path="sign-out")]
else:
    menu["Staff"] = [st.Page(_sign_in_page, title="Staff sign in", icon=":material/login:", url_path="sign-in")]
navigation = st.navigation(menu, position="top")
if st.session_state.pop("go_work", False) and work_pages:
    st.switch_page(next(iter(work_pages.values())))                 # right after signing in, open the person's own screen
navigation.run()
