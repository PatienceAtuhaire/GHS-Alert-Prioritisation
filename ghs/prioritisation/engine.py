"""Prioritisation engine: depends only on the abstract strategy (Polymorphism)."""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from ..domain import Alert, Timeliness717
from ..governance import AuditLog
from ..scoring import AlertScoringStrategy, WeightedRiskScorer
from .classification import PriorityClassifier


class PrioritizationEngine:
    """Scores alerts with the chosen strategy, classifies them, checks 7-1-7 and returns one ranked table.

    It only knows the abstract strategy, so any new scoring method works without changing this class.
    """
    def __init__(self, strategy: AlertScoringStrategy | None = None,
                 classifier: PriorityClassifier | None = None,
                 timeliness: Timeliness717 | None = None,
                 audit: AuditLog | None = None) -> None:
        """Use the given parts, or sensible defaults (weighted scorer, standard bands, 7-1-7 targets, no audit log)."""
        # each part can be replaced; the defaults are used when nothing is given
        self._strategy = strategy or WeightedRiskScorer()
        self._classifier = classifier or PriorityClassifier()
        self._timeliness = timeliness or Timeliness717()
        self._audit = audit

    @property
    def strategy(self) -> AlertScoringStrategy:
        """The scoring strategy in use."""
        return self._strategy

    def set_strategy(self, strategy: AlertScoringStrategy) -> None:
        """Swap the scoring method (must be an AlertScoringStrategy)."""
        # refuse anything that does not follow the scoring contract
        if not isinstance(strategy, AlertScoringStrategy):
            raise TypeError("strategy must implement AlertScoringStrategy")
        self._strategy = strategy

    def rank(self, alerts: Iterable[Alert]) -> pd.DataFrame:
        """Score every alert and return a table sorted most urgent first (rank 1 = top)."""
        rows = []
        for a in alerts:
            # the engine only calls score(), so any strategy works (polymorphism)
            s = self._strategy.score(a)
            t = self._timeliness.evaluate(a)
            # one row per alert: its details, score, priority and 7-1-7 result
            rows.append({
                "alert_id": a.alert_id, "district": a.district, "signal_type": a.signal_type,
                "region": a.region, "stage": a.stage.value, "cases": a.cases, "notification_hours": a.notification_hours,
                "days_to_detect": a.days_to_detect, "days_to_respond": a.days_to_respond,
                "severity": a.severity, "spread": a.spread, "vulnerability": a.vulnerability,
                "verification": a.verification, "score": s,
                "priority": self._classifier.classify(s),
                "detect_met": t.detect_met, "notify_met": t.notify_met, "respond_met": t.respond_met,
                "717_met": t.fully_met, "bottleneck": t.bottleneck.value,
            })
        # fixed column order, so the table looks the same even when it is empty
        cols = ["alert_id", "district", "region", "stage", "signal_type", "cases", "notification_hours", "days_to_detect",
                "days_to_respond", "severity", "spread", "vulnerability", "verification", "score",
                "priority", "detect_met", "notify_met", "respond_met", "717_met", "bottleneck"]
        df = pd.DataFrame(rows, columns=cols)
        if not df.empty:
            # highest score first; ties are broken by alert id so the order is stable
            df = df.sort_values(["score", "alert_id"], ascending=[False, True]).reset_index(drop=True)
            # rank 1 is the most urgent alert
            df.insert(0, "rank", df.index + 1)
        else:
            df.insert(0, "rank", [])
        # write a line in the audit log, if one was given
        if self._audit:
            self._audit.record("rank", strategy=self._strategy.name(), alerts=len(df))
        return df

    def explain(self, alert: Alert) -> dict:
        """How much each factor added to this alert's score."""
        return self._strategy.explain(alert)
