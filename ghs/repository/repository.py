"""Data access: abstract repository + CSV implementation (Abstraction)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import IO, Any

import pandas as pd

from ..domain import Alert

REQUIRED = ["alert_id", "district", "signal_type", "cases", "notification_hours", "severity",
            "spread", "vulnerability", "verification", "days_to_detect"]
OPTIONAL = ["days_to_respond", "reported_on", "status", "stage", "region"]


@dataclass
class LoadReport:
    """Outcome of a load: good alerts plus row-level rejections (no silent drops)."""
    alerts: list[Alert] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def rejected(self) -> int:
        """How many rows were refused."""
        return len(self.errors)


class AlertRepository(ABC):
    """Where alerts come from. Subclasses implement load()."""
    @abstractmethod
    def load(self) -> LoadReport:
        """Read the alerts and report any rows that were rejected."""
        ...

    def all(self) -> list[Alert]:
        """Just the valid alerts."""
        return self.load().alerts


class CsvAlertRepository(AlertRepository):
    """Reads alerts from a CSV file path or an uploaded file. Bad rows are listed in the report, never silently dropped."""
    def __init__(self, source: str | IO) -> None:
        """Remember where to read from: a file path or an uploaded file object."""
        self._source = source

    def load(self) -> LoadReport:
        """Parse the CSV, validate each row and return the good alerts plus the errors."""
        report = LoadReport()
        try:
            # pandas reads the file or upload
            df = pd.read_csv(self._source)
        except FileNotFoundError:
            raise
        except Exception as exc:                      # malformed file
            raise ValueError(f"Could not parse CSV: {exc}") from exc
        # every required column must be present
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            raise ValueError(f"CSV is missing required columns: {missing}")
        # remember alert ids already read, to catch duplicates
        seen = set()
        for i, row in df.iterrows():
            # spreadsheet line number: +1 for the header row, +1 because counting starts at 0
            line = i + 2
            try:
                aid = str(row["alert_id"]).strip()
                if aid in seen:
                    raise ValueError(f"duplicate alert_id {aid}")
                seen.add(aid)
                # optional columns are added only when they have a value
                extra: dict[str, Any] = {}
                if "days_to_respond" in df and pd.notna(row["days_to_respond"]):
                    extra["days_to_respond"] = float(row["days_to_respond"])
                if "reported_on" in df and pd.notna(row["reported_on"]):
                    extra["reported_on"] = date.fromisoformat(str(row["reported_on"])[:10])
                if "status" in df and pd.notna(row["status"]):
                    extra["status"] = str(row["status"])
                if "stage" in df and pd.notna(row["stage"]):
                    extra["stage"] = str(row["stage"])
                if "region" in df and pd.notna(row["region"]):
                    extra["region"] = str(row["region"])
                # creating the Alert checks every value; bad rows raise an error
                report.alerts.append(Alert(
                    alert_id=aid, district=row["district"], signal_type=row["signal_type"],
                    cases=row["cases"], notification_hours=row["notification_hours"],
                    severity=row["severity"], spread=row["spread"],
                    vulnerability=row["vulnerability"], verification=row["verification"],
                    days_to_detect=row["days_to_detect"], **extra))
            except (ValueError, TypeError) as exc:
                # keep the reason and carry on with the next row
                report.errors.append(f"Row {line}: {exc}")
        return report
