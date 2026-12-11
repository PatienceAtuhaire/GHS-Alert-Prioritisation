"""Append-only audit trail (closes the 'no audit log' gap in the report)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class AuditLog:
    """Records who did what and when. Kept in memory and, if a path is given, appended to a file (one JSON line each)."""
    def __init__(self, path: str | None = None) -> None:
        """Keep events in memory and, when a path is given, also append them to that file."""
        self._path = Path(path) if path else None
        self._events: list[dict] = []

    def record(self, action: str, **details) -> dict:
        """Add one entry (action name plus any details) and return it."""
        # a timestamp (UTC) plus the action and its details
        event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "action": action, **details}
        self._events.append(event)
        # also save to the file, one JSON object per line
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(event) + "\n")
        return event

    @property
    def events(self) -> list[dict]:
        """A copy of all entries recorded in this session."""
        # a copy, so the log cannot be changed from outside
        return list(self._events)
