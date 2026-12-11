"""The Alert: one health signal with everything needed to score it.

OOP idea shown here: ENCAPSULATION. An Alert is frozen (cannot change after creation) and checks its own values,
so a bad alert (rating of 9, negative cases, empty district) can never exist anywhere in the system.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum

from .workflow import Stage


class VerificationStatus(str, Enum):
    """WHO EWAR alert-management stage reached by an alert."""
    UNVERIFIED = "Unverified"
    VERIFIED = "Verified"
    RISK_ASSESSED = "Risk assessed"


# ---- small validators: each returns the cleaned value or raises ValueError with a clear message
def _rating(name: str, value: float) -> float:
    """A number from 1 to 5, or ValueError."""
    # bool is a kind of int in Python, so True/False are rejected explicitly
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be numeric, got {value!r}")
    # ratings use a scale of 1 (low) to 5 (high)
    if not 1 <= value <= 5:
        raise ValueError(f"{name} must be within 1-5, got {value}")
    return float(value)


def _non_negative(name: str, value: float | None) -> float | None:
    """A number that is zero or more (None is allowed and passed through), or ValueError."""
    # None means 'not known yet' (for example, the response is still open)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric, got {value!r}")
    if value < 0:
        raise ValueError(f"{name} cannot be negative, got {value}")
    return float(value)


def _text(name: str, value: str) -> str:
    """A non-empty string with spaces trimmed, or ValueError."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    # trim stray spaces
    return value.strip()


@dataclass(frozen=True)
class Alert:
    """An immutable, validated public-health alert.

    Immutability + validation in ``__post_init__`` means an invalid Alert can
    never exist, so downstream scoring code needs no defensive checks.

    7-1-7 intervals (Resolve to Save Lives):
      * ``days_to_detect``   - emergence -> detection           (target <= 7 d)
      * ``notification_hours`` - detection -> public-health notification (<= 24 h)
      * ``days_to_respond``  - notification -> early response completed (<= 7 d);
        ``None`` while the response is still open.
    """
    alert_id: str
    district: str
    signal_type: str
    cases: int
    notification_hours: float
    severity: float
    spread: float
    vulnerability: float
    verification: float
    days_to_detect: float
    days_to_respond: float | None = None
    reported_on: date | None = None
    status: VerificationStatus = VerificationStatus.UNVERIFIED
    stage: Stage = Stage.RECEIVED
    region: str | None = None

    def __post_init__(self) -> None:
        """Check and clean every field. Raises ValueError with a clear message for bad input."""
        s = object.__setattr__          # the dataclass is frozen, so cleaned values are written this way
        s(self, "alert_id", _text("alert_id", self.alert_id))
        s(self, "district", _text("district", self.district))
        s(self, "signal_type", _text("signal_type", self.signal_type))
        # cases must be a whole number, zero or more
        cases = _non_negative("cases", self.cases)
        if cases is None:
            raise ValueError("cases is required")
        if cases != int(cases):
            raise ValueError("cases must be a whole number")
        s(self, "cases", int(cases))
        s(self, "notification_hours", _non_negative("notification_hours", self.notification_hours))
        # all four ratings are checked the same way
        for f in ("severity", "spread", "vulnerability", "verification"):
            s(self, f, _rating(f, getattr(self, f)))
        s(self, "days_to_detect", _non_negative("days_to_detect", self.days_to_detect))
        s(self, "days_to_respond", _non_negative("days_to_respond", self.days_to_respond))
        if not isinstance(self.status, VerificationStatus):
            s(self, "status", VerificationStatus(self.status))
        if not isinstance(self.stage, Stage):
            s(self, "stage", Stage(self.stage))
        # a closed case must say how long the response took
        if self.stage is Stage.CLOSED and self.days_to_respond is None:
            raise ValueError("a Closed alert must record days_to_respond")
        if self.region is not None:
            s(self, "region", _text("region", self.region))

    @property
    def timeliness_score(self) -> float:
        """T = max(0, min(100, 100 - 1.5 x notification hours))  (report s9.1)."""
        # faster notification gives a higher score: 0 hours = 100, about 67 hours or more = 0
        return max(0.0, min(100.0, 100.0 - 1.5 * self.notification_hours))

    @property
    def response_open(self) -> bool:
        """True while the response has not finished (no response time recorded yet)."""
        return self.days_to_respond is None
