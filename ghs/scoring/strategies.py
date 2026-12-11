"""The scoring strategies. Each one is a subclass of AlertScoringStrategy (INHERITANCE) and can be swapped for
another without changing the engine (POLYMORPHISM)."""
from __future__ import annotations

from collections.abc import Mapping

from ..domain import Alert, Timeliness717
from .base import AlertScoringStrategy

# How much each factor counts in the weighted score (must add up to 1.0 = 100%)
DEFAULT_WEIGHTS: Mapping[str, float] = {
    "Severity": 0.25, "Spread": 0.20, "Vulnerability": 0.20,
    "Verification": 0.20, "Timeliness": 0.15,
}


def _pct(rating: float) -> float:
    """Normalise a 1-5 rating to 0-100 (report s9.1)."""
    return rating / 5 * 100


class WeightedRiskScorer(AlertScoringStrategy):
    """Risk = 0.25S + 0.20P + 0.20V + 0.20Q + 0.15T (weights configurable)."""

    def __init__(self, weights: Mapping[str, float] = DEFAULT_WEIGHTS) -> None:
        """Check the weights (they must sum to 1.0) and keep a private copy."""
        self._weights = self._validate(weights)

    @staticmethod
    def _validate(weights: Mapping[str, float]) -> dict[str, float]:
        """Weights must have the five expected names, be non-negative and add up to 1.0."""
        # three checks: the right names, no negative weights, and a total of 100%
        if set(weights) != set(DEFAULT_WEIGHTS):
            raise ValueError(f"weights must define exactly {sorted(DEFAULT_WEIGHTS)}")
        if any(w < 0 for w in weights.values()):
            raise ValueError("weights cannot be negative")
        if abs(sum(weights.values()) - 1.0) > 1e-6:
            raise ValueError(f"weights must sum to 1.0, got {sum(weights.values()):.3f}")
        return dict(weights)

    @property
    def weights(self) -> dict[str, float]:
        """The weights in use (a copy, so callers cannot change them by accident)."""
        return dict(self._weights)          # defensive copy (encapsulation)

    def explain(self, alert: Alert) -> dict[str, float]:
        """Points each factor contributed, so the score can be explained."""
        w = self._weights
        return {
            "Severity": round(w["Severity"] * _pct(alert.severity), 2),
            "Spread": round(w["Spread"] * _pct(alert.spread), 2),
            "Vulnerability": round(w["Vulnerability"] * _pct(alert.vulnerability), 2),
            "Verification": round(w["Verification"] * _pct(alert.verification), 2),
            "Timeliness": round(w["Timeliness"] * alert.timeliness_score, 2),
        }

    def score(self, alert: Alert) -> float:
        """Add up the five weighted factors, giving 0-100."""
        w = self._weights
        return round(
            w["Severity"] * _pct(alert.severity) + w["Spread"] * _pct(alert.spread)
            + w["Vulnerability"] * _pct(alert.vulnerability)
            + w["Verification"] * _pct(alert.verification)
            + w["Timeliness"] * alert.timeliness_score, 2)

    def name(self) -> str:
        """Name shown to users."""
        return "Weighted Risk Score"

    def describe(self) -> str:
        """One-line description shown to users."""
        return "Transparent multi-criteria weighted sum of severity, spread, vulnerability, verification and timeliness."


class UrgencyScorer(AlertScoringStrategy):
    """Alternative: emphasises severity, case volume and notification delay."""

    CASE_CAP = 50           # cases at which the volume component saturates

    def explain(self, alert: Alert) -> dict[str, float]:
        """Points each factor contributed to the urgency score."""
        # more cases means more urgent, but only up to the cap
        volume = min(alert.cases, self.CASE_CAP) / self.CASE_CAP * 100
        delay = 100 - alert.timeliness_score          # larger delay -> more urgent
        return {
            "Severity": round(0.45 * _pct(alert.severity), 2),
            "Case volume": round(0.30 * volume, 2),
            "Delay pressure": round(0.15 * delay, 2),
            "Spread": round(0.10 * _pct(alert.spread), 2),
        }

    def score(self, alert: Alert) -> float:
        """Urgency score: the sum of its parts, never above 100."""
        return round(min(100.0, sum(self.explain(alert).values())), 2)

    def name(self) -> str:
        """Name shown to users."""
        return "Urgency Score"

    def describe(self) -> str:
        """One-line description shown to users."""
        return "Emphasises severity, case volume and notification delay for rapid-triage situations."


class Timeliness717Scorer(AlertScoringStrategy):
    """Extension: the weighted risk score, escalated when 7-1-7 targets are
    breached on an open or overdue alert. Demonstrates composition
    (wraps another strategy) without modifying the engine."""

    PENALTY = 5.0   # points added per missed interval

    def __init__(self, base: AlertScoringStrategy | None = None) -> None:
        """Wrap another scorer (the weighted risk scorer by default) and prepare the 7-1-7 evaluator."""
        # this scorer HAS another scorer inside it (composition)
        self._base = base or WeightedRiskScorer()
        self._eval = Timeliness717()

    def explain(self, alert: Alert) -> dict[str, float]:
        """The base scorer's explanation plus a line for the 7-1-7 escalation."""
        # start from the base scorer's breakdown
        parts = dict(self._base.explain(alert))
        r = self._eval.evaluate(alert)
        # count steps that were definitely late (an open response is not counted)
        missed = sum(1 for ok in (r.detect_met, r.notify_met, r.respond_met) if ok is False)
        parts["7-1-7 escalation"] = round(missed * self.PENALTY, 2)
        return parts

    def score(self, alert: Alert) -> float:
        """Score = base explanation parts added together, capped at 100."""
        return round(min(100.0, sum(self.explain(alert).values())), 2)

    def name(self) -> str:
        """Name shown to users."""
        return "Risk + 7-1-7 Escalation"

    def describe(self) -> str:
        """One-line description shown to users."""
        return f"Weighted risk plus {self.PENALTY:.0f} points for every missed 7-1-7 interval."
