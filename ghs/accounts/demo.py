"""Demo accounts for trying the app.

The administrator is always created first (first-run setup). In demonstration mode the administrator can then add these
sample accounts with one button (turn on the Demo mode switch). For real use, leave Demo mode off and add real accounts from the Accounts screen.
"""
from __future__ import annotations

from ..cases.model import Role
from .service import AuthService
from .store import User

DEMO_PASSWORD = "Demo-Pass-2026"
DEMO_USERS = [("call.desk", "Call desk officer", Role.CALL_DESK),
              ("district.lead", "District health officer", Role.DISTRICT),
              ("lab.officer", "Laboratory officer", Role.LAB),
              ("pheoc.officer", "Regional centre officer", Role.PHEOC),
              ("analyst", "Command centre analyst", Role.ANALYST)]


def add_demo_users(auth: AuthService, actor: User) -> int:
    """Add any missing demo accounts on behalf of an administrator. Returns how many were created."""
    # skip accounts that already exist
    existing = {u.username for u in auth.list_users(actor)}
    created = 0
    for username, name, role in DEMO_USERS:
        if username not in existing:
            auth.create_account(actor, username, name, role, DEMO_PASSWORD)
            created += 1
    return created
