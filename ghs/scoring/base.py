"""Abstraction: the scoring contract every strategy must honour."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..domain import Alert


class AlertScoringStrategy(ABC):
    """Strategy interface (Abstraction + Polymorphism)."""

    @abstractmethod
    def score(self, alert: Alert) -> float:
        """Return a 0-100 priority score."""

    @abstractmethod
    def name(self) -> str:
        """Human-readable strategy name."""

    @abstractmethod
    def describe(self) -> str:
        """One-line plain-language description of the method."""

    def explain(self, alert: Alert) -> dict[str, float]:
        """Per-component contribution to the score (transparency).
        Default: a single opaque component; subclasses should override."""
        # a simple default: one lump sum. Subclasses give a breakdown per factor
        return {"Total": self.score(alert)}

    def __repr__(self) -> str:
        """Show the class and strategy name, which helps when debugging."""
        return f"<{self.__class__.__name__} '{self.name()}'>"
