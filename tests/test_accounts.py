"""Sign-in, password hashing, the user store and the SQLite case store."""
from datetime import date, timedelta

import pytest

from ghs.accounts import (
    LOCK_SECONDS,
    MAX_FAILURES,
    AuthService,
    InMemoryUserRepository,
    SqliteUserRepository,
    hash_password,
    verify_password,
)
from ghs.accounts.admin import main as admin_main
from ghs.accounts.demo import DEMO_PASSWORD, DEMO_USERS, add_demo_users
from ghs.cases import Assessment, CaseService, Role, SqliteCaseRepository

GOOD = "a-long-enough-pass"


class Tick:
    """Controllable clock (seconds) for the lock-out tests."""
    def __init__(self):
        """Start the fake clock at zero."""
        self.t = 1000.0

    def __call__(self):
        """Return the fake time."""
        return self.t


# ---- passwords
def test_hash_is_salted_and_verifies():
    """Hash is salted and verifies."""
    a, b = hash_password(GOOD), hash_password(GOOD)
    assert a != b                                   # a fresh salt every time
    assert GOOD not in a                            # the password itself is never stored
    assert verify_password(GOOD, a) and not verify_password("wrong-password!", a)


def test_short_password_is_rejected():
    """Short password is rejected."""
    with pytest.raises(ValueError):
        hash_password("short")


@pytest.mark.parametrize("stored", ["", "garbage", "md5$1$aa$bb", "pbkdf2_sha256$x$zz$yy"])
def test_malformed_stored_hash_fails_closed(stored):
    """Malformed stored hash fails closed."""
    assert verify_password(GOOD, stored) is False


# ---- accounts and sign-in
def make_auth(clock=None):
    """An AuthService with an in-memory store and a controllable clock."""
    return AuthService(InMemoryUserRepository(), clock) if clock else AuthService(InMemoryUserRepository())


def test_create_and_sign_in():
    """Create and sign in."""
    auth = make_auth()
    auth.create_user("Call.Desk", "Desk Officer", Role.CALL_DESK, GOOD)
    user = auth.authenticate(" call.desk ", GOOD)          # usernames are case-insensitive and trimmed
    assert user and user.role is Role.CALL_DESK and user.password_hash != GOOD


def test_wrong_password_and_unknown_user_look_the_same():
    """Wrong password and unknown user look the same."""
    auth = make_auth()
    auth.create_user("lab.officer", "Lab", Role.LAB, GOOD)
    assert auth.authenticate("lab.officer", "nope-nope-nope") is None
    assert auth.authenticate("nobody", GOOD) is None


@pytest.mark.parametrize("name,role", [("ab", Role.LAB), ("bad name!", Role.LAB), ("fine.name", Role.COMMUNITY)])
def test_create_user_validation(name, role):
    """Create user validation."""
    with pytest.raises(ValueError):
        make_auth().create_user(name, "X", role, GOOD)


def test_blank_display_name_rejected():
    """Blank display name rejected."""
    with pytest.raises(ValueError):
        make_auth().create_user("fine.name", "  ", Role.LAB, GOOD)


def test_lockout_after_repeated_failures_then_recovers():
    """Lockout after repeated failures then recovers."""
    clock = Tick()
    auth = make_auth(clock)
    auth.create_user("district.lead", "D", Role.DISTRICT, GOOD)
    for _ in range(MAX_FAILURES):
        assert auth.authenticate("district.lead", "wrong-wrong-wrong") is None
    with pytest.raises(PermissionError):
        auth.authenticate("district.lead", GOOD)            # even the right password is refused while locked
    clock.t += LOCK_SECONDS + 1
    assert auth.authenticate("district.lead", GOOD) is not None


def test_success_clears_failures():
    """Success clears failures."""
    auth = make_auth()
    auth.create_user("analyst", "A", Role.ANALYST, GOOD)
    for _ in range(MAX_FAILURES - 1):
        auth.authenticate("analyst", "wrong-wrong-wrong")
    assert auth.authenticate("analyst", GOOD)
    assert auth.authenticate("analyst", "wrong-wrong-wrong") is None      # counter restarted, so not locked


# ---- stores
def test_sqlite_user_repository_round_trip_and_replace(tmp_path):
    """Sqlite user repository round trip and replace."""
    repo = SqliteUserRepository(tmp_path / "db" / "t.db")
    auth = AuthService(repo)
    auth.create_user("pheoc.officer", "P", Role.PHEOC, GOOD)
    assert SqliteUserRepository(tmp_path / "db" / "t.db").get("pheoc.officer").role is Role.PHEOC     # survives a restart
    auth.create_user("pheoc.officer", "P2", Role.PHEOC, GOOD)                                          # same username replaces
    assert [u.display_name for u in repo.all()] == ["P2"] and repo.get("missing") is None


def test_sql_injection_text_is_just_text(tmp_path):
    """Sql injection text is just text."""
    repo = SqliteUserRepository(tmp_path / "t.db")
    assert repo.get("x' OR '1'='1") is None


def test_first_account_is_the_administrator_and_setup_closes():
    """First account is the administrator and setup closes."""
    auth = AuthService(InMemoryUserRepository())
    assert not auth.has_users()
    admin = auth.create_first_admin("boss", "The Boss", "a-long-password")
    assert admin.role is Role.ADMIN and auth.has_users()
    with pytest.raises(PermissionError):
        auth.create_first_admin("intruder", "Intruder", "a-long-password")


def test_only_an_administrator_can_create_and_list_accounts():
    """Only an administrator can create and list accounts."""
    auth = AuthService(InMemoryUserRepository())
    admin = auth.create_first_admin("boss", "The Boss", "a-long-password")
    nurse = auth.create_account(admin, "nurse1", "Nurse One", Role.CALL_DESK, "a-long-password")
    assert [u.username for u in auth.list_users(admin)] == ["boss", "nurse1"]
    with pytest.raises(PermissionError):
        auth.create_account(nurse, "x.user", "X", Role.LAB, "a-long-password")
    with pytest.raises(PermissionError):
        auth.list_users(nurse)
    with pytest.raises(ValueError):
        auth.create_account(admin, "nurse1", "Duplicate", Role.LAB, "a-long-password")


def test_add_demo_users_fills_only_the_missing_ones():
    """Add demo users fills only the missing ones."""
    auth = AuthService(InMemoryUserRepository())
    admin = auth.create_first_admin("boss", "The Boss", "a-long-password")
    assert add_demo_users(auth, admin) == len(DEMO_USERS)
    assert add_demo_users(auth, admin) == 0
    assert auth.authenticate("analyst", DEMO_PASSWORD).role is Role.ANALYST

def test_admin_tool_rejects_bad_arguments(capsys):
    """Admin tool rejects bad arguments."""
    assert admin_main(["only-one"]) == 2
    assert admin_main(["name", "Name", "not_a_role"]) == 2


def test_admin_tool_creates_account(monkeypatch, tmp_path):
    """Admin tool creates account."""
    answers = iter([GOOD, GOOD])
    monkeypatch.setattr("getpass.getpass", lambda _p="": next(answers))
    monkeypatch.setenv("GHS_DB", str(tmp_path / "data" / "ghs.db"))
    assert admin_main(["new.user", "New User", "lab"]) == 0
    assert SqliteUserRepository(tmp_path / "data" / "ghs.db").get("new.user").role is Role.LAB


def test_admin_tool_password_mismatch(monkeypatch, tmp_path):
    """Admin tool password mismatch."""
    monkeypatch.setenv("GHS_DB", str(tmp_path / "ghs.db"))
    answers = iter([GOOD, "different-pass-word"])
    monkeypatch.setattr("getpass.getpass", lambda _p="": next(answers))
    assert admin_main(["new.user", "New User", "lab"]) == 1


# ---- SQLite case store behaves like the other stores
def test_sqlite_case_repository_full_flow(tmp_path):
    """Sqlite case repository full flow."""
    path = tmp_path / "ghs.db"
    svc = CaseService(SqliteCaseRepository(path))
    case = svc.submit(signal_type="Suspected cholera", description="Many people with diarrhoea.", region="Ankole",
                      district="Mbarara", cases=5, onset=date.today() - timedelta(days=1))
    assert case.case_id == "RPT-0001"
    svc.perform(case.case_id, Role.CALL_DESK, "desk_verify", "Checked", Assessment(3, 3, 3), actor="call.desk")
    reopened = CaseService(SqliteCaseRepository(path))              # a new service on the same file sees the saved state
    assert reopened.get("RPT-0001").stage.value == "Desk verified"
    assert reopened.submit(signal_type="Other", description="Sick animals.", region="Ankole", district="Mbarara", cases=1,
                           onset=date.today()).case_id == "RPT-0002"
    with pytest.raises(KeyError):
        reopened.get("RPT-9999")
