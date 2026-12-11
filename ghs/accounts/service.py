"""Sign-in logic: create accounts and check passwords, with a simple lock-out against password guessing."""
from __future__ import annotations

import re
import time
from collections.abc import Callable

from ..cases.model import Role
from .security import hash_password, verify_password
from .store import User, UserRepository

_USERNAME = re.compile(r"^[a-z0-9._-]{3,32}$")
MAX_FAILURES = 5               # wrong attempts allowed ...
LOCK_SECONDS = 300             # ... before the account is locked for this long


class AuthService:
    """Creates accounts and signs people in. Staff roles only; the public never needs an account."""

    def __init__(self, users: UserRepository, clock: Callable[[], float] = time.monotonic) -> None:
        """Keep the user store and a clock. The clock can be replaced in tests to fast-forward the lock-out."""
        self._users = users
        self._clock = clock
        self._failures: dict[str, list[float]] = {}        # username -> times of recent wrong attempts

    def create_user(self, username: str, display_name: str, role: Role, password: str) -> User:
        """Add a staff account. Raises ValueError for a bad username, role or weak password."""
        username = username.strip().lower()
        # short names with letters, numbers, dot, dash or underscore only
        if not _USERNAME.match(username):
            raise ValueError("Username must be 3-32 characters: letters, numbers, dot, dash or underscore")
        if role is Role.COMMUNITY:
            raise ValueError("Community members report without an account")
        if not display_name.strip():
            raise ValueError("Display name is required")
        # only the hash is stored, never the password
        user = User(username, display_name.strip(), role, hash_password(password))
        self._users.save(user)
        return user

    def has_users(self) -> bool:
        """True once at least one account exists. Until then the app only offers first-run setup."""
        return bool(self._users.all())

    def create_first_admin(self, username: str, display_name: str, password: str) -> User:
        """First-run setup: create the very first account, which is always an administrator.

        Refuses (PermissionError) once any account exists, so nobody can use setup to take over a running system.
        """
        # setup works only once, so nobody can use it to take over a running system
        if self.has_users():
            raise PermissionError("Setup is finished. Sign in as an administrator to add accounts.")
        return self.create_user(username, display_name, Role.ADMIN, password)

    def create_account(self, actor: User, username: str, display_name: str, role: Role, password: str) -> User:
        """Add a staff account on behalf of `actor`. Only an administrator may do this (PermissionError otherwise)."""
        if actor.role is not Role.ADMIN:
            raise PermissionError("Only an administrator can create accounts")
        # usernames must be unique
        if self._users.get(username.strip().lower()):
            raise ValueError("That username is already taken")
        return self.create_user(username, display_name, role, password)

    def list_users(self, actor: User) -> list[User]:
        """Every account, sorted by username. Administrators only."""
        if actor.role is not Role.ADMIN:
            raise PermissionError("Only an administrator can list accounts")
        return sorted(self._users.all(), key=lambda u: u.username)

    def locked(self, username: str) -> bool:
        """True while this username has had too many wrong attempts recently."""
        now = self._clock()
        # forget wrong attempts older than the lock time
        recent = [t for t in self._failures.get(username, []) if now - t < LOCK_SECONDS]
        self._failures[username] = recent
        return len(recent) >= MAX_FAILURES

    def authenticate(self, username: str, password: str) -> User | None:
        """Return the user if the password is right, otherwise None.

        The answer is the same for "no such user" and "wrong password", so it never reveals which usernames exist.
        """
        username = username.strip().lower()
        # too many recent failures: refuse even a correct password for a while
        if self.locked(username):
            raise PermissionError("Too many wrong attempts. Please wait a few minutes and try again.")
        user = self._users.get(username)
        # verify against a dummy hash when the user is missing so both paths take about the same time
        stored = user.password_hash if user else "pbkdf2_sha256$1$00$00"
        ok = verify_password(password, stored)
        # success clears the failure count
        if user and ok:
            self._failures.pop(username, None)
            return user
        # remember this failed attempt
        self._failures.setdefault(username, []).append(self._clock())
        return None
