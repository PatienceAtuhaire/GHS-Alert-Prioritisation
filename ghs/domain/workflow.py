"""Alert workflow state machine, mirroring the national escalation path:
received (call centre / web / SMS) > desk verification > district verification >
regional PHEOC escalation > response > closed. Illegal jumps are rejected."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class Stage(str, Enum):
    """Every place a case can be. DISMISSED means "checked and not a health threat"."""
    RECEIVED = "Received"
    DESK_VERIFIED = "Desk verified"
    DISTRICT_VERIFIED = "District verified"
    PHEOC_ESCALATED = "PHEOC escalated"
    RESPONDING = "Responding"
    CLOSED = "Closed"
    DISMISSED = "Dismissed"

    @property
    def order(self) -> int:
        """Position in the list above (0 = Received). Useful for sorting."""
        return list(Stage).index(self)


# The normal route a real threat follows, left to right (Dismissed is a side exit, so it is not here)
PIPELINE = [Stage.RECEIVED, Stage.DESK_VERIFIED, Stage.DISTRICT_VERIFIED,
            Stage.PHEOC_ESCALATED, Stage.RESPONDING, Stage.CLOSED]

# The state machine: from each stage, which stages may come next. Anything else is rejected.
ALLOWED: dict[Stage, frozenset[Stage]] = {
    Stage.RECEIVED: frozenset({Stage.DESK_VERIFIED, Stage.DISMISSED}),
    Stage.DESK_VERIFIED: frozenset({Stage.DISTRICT_VERIFIED, Stage.DISMISSED}),
    Stage.DISTRICT_VERIFIED: frozenset({Stage.PHEOC_ESCALATED, Stage.RESPONDING, Stage.CLOSED, Stage.DISMISSED}),
    Stage.PHEOC_ESCALATED: frozenset({Stage.RESPONDING}),
    Stage.RESPONDING: frozenset({Stage.CLOSED}),
    Stage.CLOSED: frozenset(),
    Stage.DISMISSED: frozenset(),
}


@dataclass(frozen=True)
class Transition:
    """One entry in a workflow history: the stage reached, when, and an optional note."""
    stage: Stage
    at: datetime
    note: str = ""


@dataclass
class AlertWorkflow:
    """Tracks one alert through the stages with a timestamped history."""
    stage: Stage = Stage.RECEIVED
    history: list[Transition] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Record the starting stage in the history."""
        # every case starts with its first stage already in the history
        if not self.history:
            self.history.append(Transition(self.stage, datetime.now(timezone.utc)))

    @property
    def is_terminal(self) -> bool:
        """True when no further move is possible (Closed or Dismissed)."""
        # a stage with no allowed next stage is the end of the road
        return not ALLOWED[self.stage]

    def can_advance(self, to: Stage) -> bool:
        """Is moving to stage `to` allowed from where we are now?"""
        return to in ALLOWED[self.stage]

    def advance(self, to: Stage, note: str = "", at: datetime | None = None) -> Stage:
        """Move to stage `to` and record it. Raises ValueError for a jump that is not allowed."""
        # the ALLOWED table above decides which moves are legal
        if not self.can_advance(to):
            raise ValueError(f"Illegal transition {self.stage.value} -> {to.value}")
        self.stage = to
        # keep a timestamped record of every move
        self.history.append(Transition(to, at or datetime.now(timezone.utc), note))
        return self.stage

    def hours_in_stage(self, now: datetime | None = None) -> float:
        """How long the case has been waiting in its current stage, in hours."""
        now = now or datetime.now(timezone.utc)
        # convert seconds to hours
        return round((now - self.history[-1].at).total_seconds() / 3600, 2)
