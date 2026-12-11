"""Maps continuous scores to operational priority levels."""
from __future__ import annotations

LEVELS = ("Critical", "High", "Moderate", "Low")


class PriorityClassifier:
    """Critical >= 80, High >= 60, Moderate >= 40, else Low (report s9.2)."""

    def __init__(self, critical: float = 80, high: float = 60, moderate: float = 40) -> None:
        """Set the score limits for Critical, High and Moderate. They must be in strictly descending order."""
        if not critical > high > moderate > 0:
            raise ValueError("thresholds must satisfy critical > high > moderate > 0")
        self._bands: list[tuple[float, str]] = [(critical, "Critical"), (high, "High"), (moderate, "Moderate")]

    def classify(self, score: float) -> str:
        """Turn a 0-100 score into Critical / High / Moderate / Low."""
        if not 0 <= score <= 100:
            raise ValueError(f"score must be within 0-100, got {score}")
        for floor, label in self._bands:
            if score >= floor:
                return label
        return "Low"
