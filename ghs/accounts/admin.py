"""Command-line tool to add a staff account:  python -m ghs.accounts.admin <username> "<Full name>" <role>

The password is typed at a hidden prompt, so it never appears in shell history. Roles: admin, call_desk, district, lab, pheoc, analyst.
"""
from __future__ import annotations

import getpass
import os
import sys
from pathlib import Path

from ..cases.model import Role
from .service import AuthService
from .store import SqliteUserRepository

ROLES = {"call_desk": Role.CALL_DESK, "district": Role.DISTRICT, "lab": Role.LAB, "pheoc": Role.PHEOC, "analyst": Role.ANALYST, "admin": Role.ADMIN}


def main(argv: list[str]) -> int:
    """Create the account; return the exit code."""
    # expect exactly: username, full name, role
    if len(argv) != 3 or argv[2] not in ROLES:
        print(__doc__)
        return 2
    # typed at a hidden prompt, so it never shows on screen or in history
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match")
        return 1
    db = Path(os.environ.get("GHS_DB") or Path(__file__).resolve().parents[2] / "data" / "ghs.db")     # GHS_DB overrides the location
    try:
        AuthService(SqliteUserRepository(db)).create_user(argv[0], argv[1], ROLES[argv[2]], password)
    except ValueError as error:
        print(error)
        return 1
    print("Account created")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
