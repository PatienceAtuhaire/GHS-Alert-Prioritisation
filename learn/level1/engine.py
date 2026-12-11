"""STEP 3: POLYMORPHISM. The engine works with ANY scorer, because it only knows the contract.

The full project's version: ghs/prioritisation/engine.py.
"""
from alert import Alert
from scorers import ScoringStrategy


class Engine:
    """Ranks alerts using whichever scoring strategy it is given."""

    def __init__(self, strategy: ScoringStrategy) -> None:
        """Start with a first scoring strategy."""
        self._strategy = strategy

    def set_strategy(self, strategy: ScoringStrategy) -> None:
        """Swap the scoring method while the program runs."""
        if not isinstance(strategy, ScoringStrategy):
            raise TypeError("strategy must be a ScoringStrategy")
        self._strategy = strategy

    def rank(self, alerts: list[Alert]) -> list[tuple[Alert, float]]:
        """Most urgent first. Notice: no 'if scorer is X' anywhere. It just calls score()."""
        scored = [(a, self._strategy.score(a)) for a in alerts]
        return sorted(scored, key=lambda pair: pair[1], reverse=True)
