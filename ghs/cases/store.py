"""Case storage: abstract repository, JSON file implementation, in-memory implementation for tests."""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path

from .model import AlertCase


class CaseRepository(ABC):
    """Where cases are kept. Subclasses only decide how to read all cases and save one."""
    @abstractmethod
    def all(self) -> list[AlertCase]:
        """Every stored case."""
        ...

    @abstractmethod
    def save(self, case: AlertCase) -> None:
        """Insert or update one case."""
        ...

    def get(self, case_id: str) -> AlertCase:
        """One case by reference; raises KeyError if unknown."""
        for c in self.all():
            if c.case_id == case_id:
                return c
        raise KeyError(f"No case with reference {case_id}")

    def next_id(self) -> str:
        """The next free reference, e.g. RPT-0004."""
        # take the number part of each existing reference (RPT-0004 gives 4)
        nums = [int(c.case_id.split("-")[-1]) for c in self.all() if c.case_id.split("-")[-1].isdigit()]
        # next number, with leading zeros
        return f"RPT-{(max(nums) + 1 if nums else 1):04d}"


class InMemoryCaseRepository(CaseRepository):
    """Keeps cases in memory only (used by tests and demos)."""
    def __init__(self) -> None:
        """Start with no cases."""
        self._cases: dict[str, AlertCase] = {}

    def all(self) -> list[AlertCase]:
        """Every stored case."""
        return list(self._cases.values())

    def save(self, case: AlertCase) -> None:
        """Insert or update one case."""
        self._cases[case.case_id] = case


class JsonCaseRepository(CaseRepository):
    """Whole-file JSON store: simple, readable, good enough for a prototype (not for concurrent production use)."""

    def __init__(self, path: str | Path) -> None:
        """Remember the JSON file path (the file is created on the first save)."""
        self._path = Path(path)

    def _read(self) -> dict[str, dict]:
        """Read the file into a dict keyed by reference (empty if no file yet)."""
        # no file yet means no cases
        if not self._path.exists():
            return {}
        try:
            return {d["case_id"]: d for d in json.loads(self._path.read_text(encoding="utf-8"))}
        except (json.JSONDecodeError, KeyError) as exc:
            raise ValueError(f"Case file {self._path.name} is damaged: {exc}") from exc

    def all(self) -> list[AlertCase]:
        """Every stored case."""
        return [AlertCase.from_dict(d) for d in self._read().values()]

    def save(self, case: AlertCase) -> None:
        """Insert or update one case and rewrite the file safely."""
        data = self._read()
        data[case.case_id] = case.to_dict()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # write to a temporary file first
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(list(data.values()), indent=1), encoding="utf-8")
        tmp.replace(self._path)                       # atomic swap: a crash cannot leave half a file
