"""Headless UI tests: every screen renders without exceptions and the main user journeys work."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent

HEADER = f"""
import sys
sys.path[:0] = [r"{ROOT}", r"{ROOT / 'dashboard'}"]
import streamlit as st
from ghs.cases import CaseService, InMemoryCaseRepository, Role
from ui import inject_css
inject_css()
if "svc" not in st.session_state:
    st.session_state["svc"] = CaseService(InMemoryCaseRepository())
service = st.session_state["svc"]
"""


def app(body: str, seed: bool = False) -> AppTest:
    """Run a small Streamlit script headlessly and return the test handle."""
    code = HEADER + ("service.seed_samples()\n" if seed else "") + body
    at = AppTest.from_string(code, default_timeout=60)
    return at.run()


def texts(at: AppTest) -> str:
    """All text the page showed, joined into one string."""
    return " ".join(m.value for m in at.markdown)


def no_errors(at: AppTest) -> None:
    """Fail the test if the page raised any exception."""
    assert not at.exception, [e.value for e in at.exception]


def test_home_shows_target_and_all_role_cards():
    """Home shows target and all role cards."""
    pages = "{r: st.Page(lambda: None, title=r.value, url_path=r.name.lower()) for r in Role}"
    at = app(f"from views import home as views_home\nst.navigation([st.Page(lambda: views_home.render(service, {pages}), title='Home')], position='hidden').run()")
    no_errors(at)
    t = texts(at)
    for step in ("Community member", "Call desk", "Command centre", "7-1-7 target"):
        assert step in t


def test_report_form_accepts_valid_report_and_shows_reference():
    """Report form accepts valid report and shows reference."""
    at = app("from views import community as views_community\nviews_community.render_report(service)")
    no_errors(at)
    next(t for t in at.text_area if t.label.startswith("Tell us")).set_value("Four people with bleeding and high fever.")
    next(t for t in at.text_input if t.label == "District").set_value("Kisoro")
    next(b for b in at.button if "Send report" in b.label).click()
    at.run()
    no_errors(at)
    assert at.session_state["last_ref"] == "RPT-0001"
    assert "RPT-0001" in texts(at)


def test_report_form_rejects_phone_numbers():
    """Report form rejects phone numbers."""
    at = app("from views import community as views_community\nviews_community.render_report(service)")
    next(t for t in at.text_area if t.label.startswith("Tell us")).set_value("Call the chief on 0701234567")
    next(t for t in at.text_input if t.label == "District").set_value("Kisoro")
    next(b for b in at.button if "Send report" in b.label).click()
    at.run()
    no_errors(at)
    assert "last_ref" not in at.session_state and "Please fix this" in texts(at)


def test_track_unknown_reference_gives_friendly_message():
    """Track unknown reference gives friendly message."""
    at = app("from views import community as views_community\nviews_community.render_track(service)")
    at.text_input[0].set_value("RPT-9999").run()
    no_errors(at)
    assert "could not find that reference" in texts(at)


def test_track_known_reference_shows_public_message_only():
    """Track known reference shows public message only."""
    at = app("from views import community as views_community\nviews_community.render_track(service)", seed=True)
    at.text_input[0].set_value("rpt-0001").run()
    no_errors(at)
    assert "health worker will check it" in texts(at)


@pytest.mark.parametrize("role", ["CALL_DESK", "DISTRICT", "LAB", "PHEOC"])
def test_every_desk_renders(role):
    """Every desk renders."""
    at = app(f"from views import workdesk as views_workdesk\nviews_workdesk.render(service, Role.{role})", seed=True)
    no_errors(at)
    assert "YOU ARE HERE" in texts(at)


def test_call_desk_open_confirm_and_next_step_message():
    """Call desk open confirm and next step message."""
    at = app("from views import workdesk as views_workdesk\nviews_workdesk.render(service, Role.CALL_DESK)", seed=True)
    next(b for b in at.button if b.label == "Open").click()
    at.run()
    no_errors(at)
    assert "Back to inbox" in " ".join(b.label for b in at.button) and "What the community said" in texts(at)
    next(b for b in at.button if b.label == "Confirm").click()
    at.run()
    no_errors(at)
    t = texts(at)
    assert "is now" in t and "District team" in t                      # flash message says where the case goes next


def test_dismiss_without_note_shows_error_not_crash():
    """Dismiss without note shows error not crash."""
    at = app("from views import workdesk as views_workdesk\nviews_workdesk.render(service, Role.CALL_DESK)", seed=True)
    next(b for b in at.button if b.label == "Open").click()
    at.run()
    radio = next(r for r in at.radio if r.label == "What do you want to do?")
    radio.set_value(next(o for o in radio.options if "not a health threat" in o)).run()
    next(b for b in at.button if b.label == "Confirm").click()
    at.run()
    no_errors(at)
    assert "Could not save" in texts(at)


def test_lab_desk_empty_inbox_message():
    """Lab desk empty inbox message."""
    at = app("from views import workdesk as views_workdesk\nviews_workdesk.render(service, Role.LAB)", seed=True)
    no_errors(at)
    assert "All caught up" in texts(at)


def test_command_centre_demo_and_live_modes():
    """Command centre demo and live modes."""
    body = "from views import command as views_command\nviews_command.render(service)"
    at = app(body)
    no_errors(at)
    assert "Command centre" in texts(at) and len(at.tabs) == 4
    next(r for r in at.radio if r.label == "Where do the alerts come from?").set_value("Live reports").run()
    no_errors(at)
    assert "No scored alerts yet" in texts(at)


# ---- sign-in screen
LOGIN = """
from ghs.accounts import AuthService, InMemoryUserRepository
from views import login as views_login
if "auth" not in st.session_state:
    a = AuthService(InMemoryUserRepository())
    a.create_user("call.desk", "Desk Officer", Role.CALL_DESK, "a-long-enough-pass")
    st.session_state["auth"] = a
user = views_login.render(st.session_state["auth"], DEMO)
st.session_state["result"] = None if user is None else user.username
"""


def login_app(demo: bool) -> AppTest:
    """The sign-in screen, in or out of demonstration mode."""
    return app(f"DEMO = {demo}\n" + LOGIN)


def test_login_shows_form_and_demo_hint_only_in_demo_mode():
    """Login shows form and demo hint only in demo mode."""
    on, off = login_app(True), login_app(False)
    no_errors(on)
    no_errors(off)
    assert "Sample accounts" in " ".join(e.label for e in on.expander)
    assert not off.expander


def test_login_wrong_password_shows_friendly_message_and_right_one_succeeds():
    """Login wrong password shows friendly message and right one succeeds."""
    at = login_app(False)
    at.text_input[0].set_value("call.desk")
    at.text_input[1].set_value("wrong-wrong-wrong")
    at.button[0].click().run()
    no_errors(at)
    assert "could not sign in" in texts(at).lower() and at.session_state["result"] is None
    at.text_input[1].set_value("a-long-enough-pass")
    at.button[0].click().run()
    assert at.session_state["result"] == "call.desk"


# ---- first-run setup and the administrator's accounts screen
SETUP = """
from ghs.accounts import AuthService, InMemoryUserRepository
from views import setup as views_setup
if "auth" not in st.session_state:
    st.session_state["auth"] = AuthService(InMemoryUserRepository())
user = views_setup.render(st.session_state["auth"])
st.session_state["result"] = None if user is None else user.role.name
"""


def test_setup_creates_the_administrator_and_checks_the_password_twice():
    """Setup creates the administrator and checks the password twice."""
    at = app(SETUP)
    no_errors(at)
    fields = {t.label: t for t in at.text_input}
    fields["Username"].set_value("boss")
    fields["Full name"].set_value("The Boss")
    fields["Password"].set_value("a-long-enough-pass")
    fields["Repeat password"].set_value("different-password")
    at.button[0].click().run()
    assert "do not match" in texts(at) and at.session_state["result"] is None
    next(t for t in at.text_input if t.label == "Repeat password").set_value("a-long-enough-pass")
    at.button[0].click().run()
    no_errors(at)
    assert at.session_state["result"] == "ADMIN"


ACCOUNTS = """
from ghs.accounts import AuthService, InMemoryUserRepository
from views import accounts as views_accounts
if "auth" not in st.session_state:
    a = AuthService(InMemoryUserRepository())
    st.session_state["admin"] = a.create_first_admin("boss", "The Boss", "a-long-enough-pass")
    st.session_state["auth"] = a
views_accounts.render(st.session_state["auth"], st.session_state["admin"], True)
"""


def test_admin_can_create_a_staff_account_from_the_accounts_screen():
    """Admin can create a staff account from the accounts screen."""
    at = app(ACCOUNTS)
    no_errors(at)
    fields = {t.label: t for t in at.text_input}
    fields["Username"].set_value("desk.one")
    fields["Full name"].set_value("Desk One")
    fields["Temporary password"].set_value("a-long-enough-pass")
    next(b for b in at.button if b.label == "Create account").click().run()
    no_errors(at)
    assert {u.username for u in at.session_state["auth"].list_users(at.session_state["admin"])} == {"boss", "desk.one"}


# ---- open mode: the system starts empty and runs on community reports only
def test_open_mode_has_no_sample_data_buttons_or_demo_source():
    """Open mode has no sample data buttons or demo source."""
    desk = app("from views import workdesk as views_workdesk\nviews_workdesk.render(service, Role.CALL_DESK, demo=False)")
    no_errors(desk)
    assert "No reports yet" in texts(desk) and not desk.button
    centre = app("from views import command as views_command\nviews_command.render(service, demo=False)")
    no_errors(centre)
    assert not [r for r in centre.radio if r.label == "Where do the alerts come from?"]
    assert "No scored alerts yet" in texts(centre)


def test_open_mode_a_community_report_reaches_the_call_desk():
    """Open mode: a community report reaches the call desk."""
    body = (
        "from views import workdesk as views_workdesk\n"
        "import datetime\n"
        "if not service.cases():\n"
        "    service.submit(description='Many children with fever and rash in the village', district='Gulu', region='Acholi',\n"
        "                   signal_type='Suspected measles', cases=6, onset=datetime.date.today())\n"
        "views_workdesk.render(service, Role.CALL_DESK, demo=False)"
    )
    at = app(body)
    no_errors(at)
    assert "No reports yet" not in texts(at)


def test_mode_toggle_switches_between_open_and_demonstration(tmp_path, monkeypatch):
    """The sidebar toggle switches the whole app between open mode and demonstration mode."""
    monkeypatch.setenv("GHS_DB", str(tmp_path / "t.db"))
    monkeypatch.delenv("GHS_DEMO_MODE", raising=False)
    monkeypatch.delenv("GHS_LOCK_MODE", raising=False)
    at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()
    no_errors(at)
    toggle = at.sidebar.toggle[0]
    assert toggle.label == "Demonstration mode" and toggle.value is False
    assert "Open mode" in " ".join(c.value for c in at.sidebar.caption)
    toggle.set_value(True).run()
    no_errors(at)
    assert at.sidebar.toggle[0].value is True
    assert "Demonstration mode** adds" in " ".join(c.value for c in at.sidebar.caption)


def test_locked_mode_hides_the_toggle(tmp_path, monkeypatch):
    """GHS_LOCK_MODE=1 removes the toggle so visitors cannot change the mode."""
    monkeypatch.setenv("GHS_DB", str(tmp_path / "t.db"))
    monkeypatch.setenv("GHS_LOCK_MODE", "1")
    at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()
    no_errors(at)
    assert len(at.sidebar.toggle) == 0
