"""Summary, district and 7-1-7 analytics."""
from __future__ import annotations

import pandas as pd

from ..domain import Stage
from .classification import LEVELS


class AlertAnalytics:
    """Summary tables and 7-1-7 figures calculated from the ranked alerts table."""
    def __init__(self, ranked: pd.DataFrame) -> None:
        """Keep the ranked table that every summary is calculated from."""
        self._df = ranked

    def summary(self) -> dict[str, float]:
        """Headline numbers: total, mean score, mean delay and how many alerts at each priority."""
        d = self._df
        if d.empty:
            return {"total": 0, "mean_score": 0.0, "mean_delay": 0.0,
                    **{k.lower(): 0 for k in LEVELS}}
        # how many alerts at each priority
        counts = d["priority"].value_counts()
        return {"total": len(d), "mean_score": round(d["score"].mean(), 2),
                "mean_delay": round(d["notification_hours"].mean(), 2),
                **{k.lower(): int(counts.get(k, 0)) for k in LEVELS}}

    def priority_distribution(self) -> pd.DataFrame:
        """Number of alerts per priority level (levels with none show 0)."""
        # reindex so levels with no alerts still show 0
        c = self._df["priority"].value_counts().reindex(LEVELS, fill_value=0)
        return c.rename_axis("priority").reset_index(name="alerts")

    def by_district(self) -> pd.DataFrame:
        """Alerts, average score and delay per district, most urgent first."""
        if self._df.empty:
            return pd.DataFrame(columns=["district", "alerts", "mean_score", "mean_delay"])
        g = self._df.groupby("district").agg(
            alerts=("alert_id", "count"), mean_score=("score", "mean"),
            mean_delay=("notification_hours", "mean"), cases=("cases", "sum")).round(2)
        return g.sort_values("mean_score", ascending=False).reset_index()

    # ---- 7-1-7 ---------------------------------------------------------
    def compliance_717(self) -> dict[str, float]:
        """Percent of alerts meeting each 7-1-7 target. Response figures use finished alerts only."""
        d = self._df
        if d.empty:
            return {"detect": 0.0, "notify": 0.0, "respond": 0.0, "all": 0.0, "closed": 0}
        # only finished responses can be judged against the respond target
        closed = d[d["respond_met"].notna()]
        # percentage of True values, or 0 when there is nothing to measure
        pct = lambda s: round(float(s.mean()) * 100, 1) if len(s) else 0.0
        return {
            "detect": pct(d["detect_met"].astype(float)),
            "notify": pct(d["notify_met"].astype(float)),
            "respond": pct(closed["respond_met"].astype(float)) if len(closed) else 0.0,
            "all": pct(closed["717_met"].astype(float)) if len(closed) else 0.0,
            "closed": int(len(closed)),
        }

    def bottlenecks(self) -> pd.DataFrame:
        """How many alerts fall in each bottleneck category."""
        return (self._df["bottleneck"].value_counts().rename_axis("bottleneck")
                .reset_index(name="alerts"))

    def district_717(self) -> pd.DataFrame:
        """Percent meeting each target, per district."""
        if self._df.empty:
            return pd.DataFrame()
        g = self._df.groupby("district").agg(
            detect=("detect_met", "mean"), notify=("notify_met", "mean"),
            all_met=("717_met", "mean"))
        return (g * 100).round(0).reset_index()

    # ---- workflow ------------------------------------------------------
    def stage_counts(self) -> pd.DataFrame:
        """Number of alerts at each workflow stage."""
        # list the stages in workflow order
        order = [x.value for x in Stage]
        c = self._df["stage"].value_counts().reindex(order, fill_value=0)
        return c.rename_axis("stage").reset_index(name="alerts")

    def open_critical(self) -> pd.DataFrame:
        """Critical/High alerts not yet at PHEOC, responding or closed: escalation watch-list."""
        d = self._df
        # still early in the workflow: not yet at the regional centre
        early = d["stage"].isin(["Received", "Desk verified", "District verified"])
        return d[early & d["priority"].isin(["Critical", "High"])]
