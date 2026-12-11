"""Case storage in an SQLite database: safe for several people using the app at once."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .model import AlertCase
from .store import CaseRepository


class SqliteCaseRepository(CaseRepository):
    """Each case is one row (reference + its JSON). Writes are transactions, so a crash cannot leave a half-saved case."""

    def __init__(self, path: str | Path) -> None:
        """Remember the database file and make sure the cases table exists."""
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            # one row per case: its reference and the whole case saved as JSON text
            db.execute("CREATE TABLE IF NOT EXISTS cases (case_id TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def _connect(self) -> sqlite3.Connection:
        """Open a short-lived connection to the database file."""
        return sqlite3.connect(self._path, timeout=10)

    def all(self) -> list[AlertCase]:
        """Every stored case."""
        db = self._connect()
        try:
            # read every saved case, ordered by reference
            rows = db.execute("SELECT body FROM cases ORDER BY case_id").fetchall()
        finally:
            db.close()
        return [AlertCase.from_dict(json.loads(r[0])) for r in rows]

    def get(self, case_id: str) -> AlertCase:
        """One case by reference; raises KeyError if unknown."""
        db = self._connect()
        try:
            row = db.execute("SELECT body FROM cases WHERE case_id = ?", (case_id,)).fetchone()
        finally:
            db.close()
        if row is None:
            raise KeyError(f"No case with reference {case_id}")
        return AlertCase.from_dict(json.loads(row[0]))

    def save(self, case: AlertCase) -> None:
        """Insert or update one case."""
        with self._connect() as db:
            # insert a new case or replace the old version of the same case
            db.execute("INSERT OR REPLACE INTO cases VALUES (?, ?)", (case.case_id, json.dumps(case.to_dict())))
