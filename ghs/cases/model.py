"""Case domain: a community rumour becomes an AlertCase that moves through the workflow.

Privacy by design: no names, phone numbers or e-mail addresses are stored. PrivacyGuard rejects free text that
contains them, so personal data never reaches scoring, storage or the dashboard.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum

from ..domain import Alert, AlertWorkflow, Stage
from ..domain.alert import VerificationStatus
from ..domain.workflow import Transition


class Role(str, Enum):
    """The people who take part in the workflow."""
    COMMUNITY = "Community member"
    CALL_DESK = "Call desk"
    DISTRICT = "District team"
    LAB = "Laboratory"
    PHEOC = "Regional emergency centre"
    ANALYST = "Command centre"
    ADMIN = "Administrator"            # manages staff accounts; takes no part in the case workflow


class LabResult(str, Enum):
    """Outcome of a laboratory test."""
    PENDING = "Pending"
    POSITIVE = "Positive"
    NEGATIVE = "Negative"


class PrivacyGuard:
    """Rejects free text that looks like personal contact data."""
    _PHONE = re.compile(r"(?<!\d)(?:\+?\d[\s-]?){9,}(?!\d)")
    _EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")

    @classmethod
    def check(cls, text: str) -> str:
        """Return the text trimmed, or raise ValueError if it contains a phone number or e-mail address."""
        # a long run of digits looks like a phone number; name@site.com looks like an e-mail
        if cls._PHONE.search(text) or cls._EMAIL.search(text):
            raise ValueError("Please remove phone numbers and e-mail addresses. Describe what happened without personal details.")
        return text.strip()


@dataclass(frozen=True)
class Assessment:
    """Officer's 1-5 judgement used by the scoring model."""
    severity: int
    spread: int
    vulnerability: int

    def __post_init__(self) -> None:
        """Reject any rating outside 1 to 5."""
        for name in ("severity", "spread", "vulnerability"):
            v = getattr(self, name)
            # must be a whole number from 1 to 5 (True/False are not accepted)
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 5:
                raise ValueError(f"{name} must be a whole number from 1 to 5, got {v!r}")


@dataclass(frozen=True)
class CaseEvent:
    """One step in a case's history: who did what, when, and the stage change it caused."""
    at: datetime
    role: Role
    action: str
    from_stage: Stage
    to_stage: Stage
    note: str = ""

    @property
    def changes_stage(self) -> bool:
        """True when this step moved the case to a new stage (a lab result does not)."""
        return self.from_stage != self.to_stage

    def to_dict(self) -> dict:
        """Plain dictionary for saving to JSON."""
        return {"at": self.at.isoformat(), "role": self.role.value, "action": self.action,
                "from": self.from_stage.value, "to": self.to_stage.value, "note": self.note}

    @classmethod
    def from_dict(cls, d: dict) -> CaseEvent:
        """Rebuild an event from a saved dictionary."""
        return cls(datetime.fromisoformat(d["at"]), Role(d["role"]), d["action"], Stage(d["from"]), Stage(d["to"]), d.get("note", ""))


@dataclass
class AlertCase:
    """A community report moving through the workflow. It keeps its own history and can turn itself into a scorable Alert once an assessment exists."""
    case_id: str
    signal_type: str
    description: str
    region: str
    district: str
    cases: int
    onset: date
    received_at: datetime
    subcounty: str = ""
    setting: str = ""
    channel: str = "Web form"
    assessment: Assessment | None = None
    lab: LabResult | None = None
    events: list[CaseEvent] = field(default_factory=list)
    response_completed_at: datetime | None = None
    workflow: AlertWorkflow = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Clean the description (no personal data), check the report is complete and start the workflow."""
        # refuse personal contact details before anything is stored
        self.description = PrivacyGuard.check(self.description)
        if not self.description:
            raise ValueError("Please describe what is happening")
        if not self.district.strip() or not self.region.strip():
            raise ValueError("Region and district are required")
        if isinstance(self.cases, bool) or not isinstance(self.cases, int) or self.cases < 0:
            raise ValueError("Number affected must be a whole number, zero or more")
        # an outbreak cannot start tomorrow
        if self.onset > local_date(self.received_at):
            raise ValueError("The start date cannot be in the future")
        # when a saved case is loaded, its history is replayed step by step so every move is checked again
        replay, self.events = list(self.events), []
        self.workflow = AlertWorkflow(stage=Stage.RECEIVED, history=[Transition(Stage.RECEIVED, self.received_at)])
        for ev in replay:
            self.record(ev)

    # ---- state -----------------------------------------------------
    @property
    def stage(self) -> Stage:
        """The stage the case is in now."""
        return self.workflow.stage

    def record(self, event: CaseEvent) -> None:
        """Add an event to the history and, if it changes the stage, move the workflow (illegal moves raise ValueError)."""
        # the workflow refuses any move that is not allowed
        if event.changes_stage:
            self.workflow.advance(event.to_stage, event.note, event.at)
        self.events.append(event)

    def reached_at(self, stage: Stage) -> datetime | None:
        """When the case first reached this stage, or None if it has not."""
        if stage is Stage.RECEIVED:
            return self.received_at
        return next((e.at for e in self.events if e.to_stage is stage and e.changes_stage), None)

    @property
    def verification_rating(self) -> int:
        """1-5 confidence: grows as the report is confirmed by more people."""
        # a positive lab result gives the highest confidence; a negative one lowers it
        if self.lab is LabResult.POSITIVE:
            return 5
        base = {Stage.RECEIVED: 1, Stage.DESK_VERIFIED: 2}.get(self.stage, 4)
        return min(base, 2) if self.lab is LabResult.NEGATIVE else base

    # ---- bridge to the scoring model ---------------------------------
    def notification_hours(self, now: datetime) -> float:
        """Hours from report received until the call desk verified it (still counting if not yet verified)."""
        # notification time = how long the call desk took to verify
        done = self.reached_at(Stage.DESK_VERIFIED)
        return round(((done or now) - self.received_at).total_seconds() / 3600, 2)

    def to_alert(self, now: datetime) -> Alert | None:
        """Scorable Alert, or None until a first assessment exists / if dismissed."""
        # not scorable until the call desk has assessed it, and never if dismissed
        if self.assessment is None or self.stage is Stage.DISMISSED:
            return None
        days_respond = None
        if self.stage is Stage.CLOSED and self.response_completed_at:
            # the response clock starts when the call desk verified the report
            start = self.reached_at(Stage.DESK_VERIFIED) or self.received_at
            days_respond = round(max(0.0, (self.response_completed_at - start).total_seconds() / 86400), 2)
        # the further along the workflow, the more confirmed the alert is
        status = (VerificationStatus.RISK_ASSESSED if self.stage.order >= Stage.DISTRICT_VERIFIED.order
                  else VerificationStatus.VERIFIED if self.stage is Stage.DESK_VERIFIED else VerificationStatus.UNVERIFIED)
        # build the Alert that the scoring model understands (it checks every value again)
        return Alert(
            alert_id=self.case_id, district=self.district, signal_type=self.signal_type, cases=self.cases,
            notification_hours=self.notification_hours(now), severity=self.assessment.severity, spread=self.assessment.spread,
            vulnerability=self.assessment.vulnerability, verification=self.verification_rating,
            days_to_detect=max(0, (local_date(self.received_at) - self.onset).days), days_to_respond=days_respond,
            reported_on=local_date(self.received_at), status=status, stage=self.stage, region=self.region)

    # ---- persistence -------------------------------------------------
    def to_dict(self) -> dict:
        """Plain dictionary for saving to JSON."""
        # turn the case into plain dictionaries and lists so it can be saved
        a = self.assessment
        return {"case_id": self.case_id, "signal_type": self.signal_type, "description": self.description, "region": self.region,
                "district": self.district, "subcounty": self.subcounty, "setting": self.setting, "channel": self.channel,
                "cases": self.cases, "onset": self.onset.isoformat(), "received_at": self.received_at.isoformat(),
                "assessment": None if a is None else {"severity": a.severity, "spread": a.spread, "vulnerability": a.vulnerability},
                "lab": self.lab.value if self.lab else None,
                "response_completed_at": self.response_completed_at.isoformat() if self.response_completed_at else None,
                "events": [e.to_dict() for e in self.events]}

    @classmethod
    def from_dict(cls, d: dict) -> AlertCase:
        """Rebuild a case from a saved dictionary (the history is replayed through the workflow)."""
        return cls(
            case_id=d["case_id"], signal_type=d["signal_type"], description=d["description"], region=d["region"], district=d["district"],
            subcounty=d.get("subcounty", ""), setting=d.get("setting", ""), channel=d.get("channel", "Web form"), cases=d["cases"],
            onset=date.fromisoformat(d["onset"]), received_at=datetime.fromisoformat(d["received_at"]),
            assessment=Assessment(**d["assessment"]) if d.get("assessment") else None,
            lab=LabResult(d["lab"]) if d.get("lab") else None,
            response_completed_at=datetime.fromisoformat(d["response_completed_at"]) if d.get("response_completed_at") else None,
            events=[CaseEvent.from_dict(e) for e in d.get("events", [])])


def utcnow() -> datetime:
    """Current time in UTC (the default clock; tests pass a fake one)."""
    return datetime.now(timezone.utc)


def local_date(moment: datetime) -> date:
    """Calendar date where the system runs. Users pick dates in local time, so comparisons must too."""
    return moment.astimezone().date()
