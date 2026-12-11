"""STEP 2: ABSTRACTION, INHERITANCE and COMPOSITION. One contract, several ways to score.

The full project's versions: ghs/scoring/base.py (the contract) and ghs/scoring/strategies.py (the scorers).
"""
from abc import ABC, abstractmethod

from alert import Alert


class ScoringStrategy(ABC):
    """ABSTRACTION: says WHAT every scorer must do, not HOW. You cannot create this class directly."""

    @abstractmethod
    def score(self, alert: Alert) -> float:
        """Return a number from 0 (calm) to 100 (urgent)."""

    @abstractmethod
    def name(self) -> str:
        """A short name to show people."""


class SeverityScorer(ScoringStrategy):
    """INHERITANCE: gets the contract from ScoringStrategy and only adds its own way of scoring."""

    def score(self, alert: Alert) -> float:
        """Severity 1-5 becomes 20-100."""
        return alert.severity / 5 * 100

    def name(self) -> str:
        """Name shown to people."""
        return "Severity"


class CaseVolumeScorer(ScoringStrategy):
    """A second scorer: more cases means more urgent (2 points per case, at most 100)."""

    def score(self, alert: Alert) -> float:
        """Two points per case, at most 100."""
        return min(100.0, alert.cases * 2.0)

    def name(self) -> str:
        """Name shown to people."""
        return "Case volume"


class LatePenaltyScorer(ScoringStrategy):
    """COMPOSITION: this scorer HAS another scorer inside it and adds 5 points if notification was late (7-1-7 says within 24 hours)."""

    def __init__(self, base: ScoringStrategy) -> None:
        """Keep the scorer we are wrapping."""
        self._base = base                      # a part, not a copy of its code

    def score(self, alert: Alert) -> float:
        """The wrapped scorer's score, plus 5 points when notification took more than 24 hours."""
        late = alert.notification_hours > 24
        return min(100.0, self._base.score(alert) + (5.0 if late else 0.0))

    def name(self) -> str:
        """The wrapped scorer's name plus what this scorer adds."""
        return f"{self._base.name()} + late-notification penalty"
