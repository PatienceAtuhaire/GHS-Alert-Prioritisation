"""Scoring strategies and the abstract contract they follow."""
from .base import AlertScoringStrategy
from .strategies import DEFAULT_WEIGHTS, Timeliness717Scorer, UrgencyScorer, WeightedRiskScorer

STRATEGIES = {s().name(): s for s in (WeightedRiskScorer, UrgencyScorer, Timeliness717Scorer)}

__all__ = ["AlertScoringStrategy", "WeightedRiskScorer", "UrgencyScorer",
           "Timeliness717Scorer", "DEFAULT_WEIGHTS", "STRATEGIES"]
