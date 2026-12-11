"""Run this to SEE the five principles work together:  python demo.py"""
from alert import Alert
from engine import Engine
from scorers import CaseVolumeScorer, LatePenaltyScorer, SeverityScorer

ALERTS = [
    Alert("A1", "Gulu", cases=40, severity=2, notification_hours=10),
    Alert("A2", "Kisoro", cases=5, severity=5, notification_hours=6),
    Alert("A3", "Mbale", cases=15, severity=4, notification_hours=50),
]


def show(engine: Engine, title: str) -> None:
    """Print the ranking produced by the engine with its current scorer."""
    print(f"\n{title}")
    for rank, (alert, score) in enumerate(engine.rank(ALERTS), 1):
        print(f"  {rank}. {alert.district:<7} score {score:5.1f}")


engine = Engine(SeverityScorer())
show(engine, "Strategy 1: severity only")
engine.set_strategy(CaseVolumeScorer())                       # same engine, different behaviour
show(engine, "Strategy 2: case volume")
engine.set_strategy(LatePenaltyScorer(SeverityScorer()))      # a scorer built from another scorer
show(engine, "Strategy 3: severity + late penalty (composition)")
