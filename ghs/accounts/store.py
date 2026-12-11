"""Where user accounts are kept: an abstract store and an SQLite implementation."""
from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from ..cases.model import Role


@dataclass(frozen=True)
class User:
    """A staff account. It holds a password HASH, never the password itself."""

    username: str
    display_name: str
    role: Role
    password_hash: str


class UserRepository(ABC):
    """Contract for storing accounts, so the sign-in logic does not care where they live."""

    @abstractmethod
    def get(self, username: str) -> User | None:
        """The account with this username, or None."""

    @abstractmethod
    def save(self, user: User) -> None:
        """Create the account or replace the existing one with the same username."""

    @abstractmethod
    def all(self) -> list[User]:
        """Every account."""


class InMemoryUserRepository(UserRepository):
    """Keeps accounts in memory only (tests and demos)."""

    def __init__(self) -> None:
        """Start with no accounts."""
        self._users: dict[str, User] = {}

    def get(self, username: str) -> User | None:
        """The account with this username, or None."""
        return self._users.get(username)

    def save(self, user: User) -> None:
        """Create or replace an account."""
        self._users[user.username] = user

    def all(self) -> list[User]:
        """Every account."""
        return list(self._users.values())


class SqliteUserRepository(UserRepository):
    """Accounts in an SQLite database file (created on first use)."""

    def __init__(self, path: str | Path) -> None:
        """Remember the database file and make sure the users table exists."""
        self._path = Path(path)
        # create the data folder if it does not exist yet
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            # the table is created once; later runs keep it
            db.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, display_name TEXT NOT NULL, "
                       "role TEXT NOT NULL, password_hash TEXT NOT NULL)")

    def _connect(self) -> sqlite3.Connection:
        """Open a short-lived connection to the database file."""
        return sqlite3.connect(self._path, timeout=10)

    @staticmethod
    def _row(row: tuple) -> User:
        """Turn one database row into a User."""
        return User(row[0], row[1], Role(row[2]), row[3])

    def get(self, username: str) -> User | None:
        """The account with this username, or None."""
        db = self._connect()
        try:
            # the ? is filled in safely by SQLite, which prevents SQL injection
            row = db.execute("SELECT username, display_name, role, password_hash FROM users WHERE username = ?", (username,)).fetchone()
        finally:
            db.close()
        return self._row(row) if row else None

    def save(self, user: User) -> None:
        """Create or replace an account (values are bound as parameters, never pasted into the SQL)."""
        with self._connect() as db:
            db.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?)", (user.username, user.display_name, user.role.value, user.password_hash))

    def all(self) -> list[User]:
        """Every account, by username."""
        db = self._connect()
        try:
            rows = db.execute("SELECT username, display_name, role, password_hash FROM users ORDER BY username").fetchall()
        finally:
            db.close()
        return [self._row(r) for r in rows]
