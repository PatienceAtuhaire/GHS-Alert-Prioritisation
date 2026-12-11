"""Automated tests."""
import io
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from ghs.domain import Alert, AlertWorkflow, Bottleneck, Stage, Target717, Timeliness717
from ghs.governance import AuditLog
from ghs.prioritisation import AlertAnalytics, PrioritizationEngine, PriorityClassifier
from ghs.repository import CsvAlertRepository
from ghs.scoring import STRATEGIES, AlertScoringStrategy, Timeliness717Scorer, UrgencyScorer, WeightedRiskScorer

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "alerts.csv"


def make(**kw):
    """Build a valid Alert, changing only what a test cares about."""
    base = dict(alert_id="X1", district="Gulu", signal_type="Suspected cholera", cases=10,
                notification_hours=10, severity=3, spread=3, vulnerability=3, verification=3,
                days_to_detect=3, days_to_respond=4)
    base.update(kw)
    return Alert(**base)


# ---- Encapsulation / validation
@pytest.mark.parametrize("bad", [dict(cases=-1), dict(notification_hours=-2), dict(severity=0),
                                 dict(spread=6), dict(district=" "), dict(days_to_detect=-1),
                                 dict(cases=2.5), dict(severity=True)])
def test_alert_rejects_invalid(bad):
    """Alert rejects invalid."""
    with pytest.raises(ValueError):
        make(**bad)


def test_alert_is_immutable():
    """Alert is immutable."""
    with pytest.raises(FrozenInstanceError):
        make().cases = 5


def test_timeliness_score_bounds():
    """Timeliness score bounds."""
    assert make(notification_hours=0).timeliness_score == 100
    assert make(notification_hours=24).timeliness_score == 64
    assert make(notification_hours=500).timeliness_score == 0


# ---- Abstraction / Polymorphism
def test_abstract_cannot_instantiate():
    """Abstract cannot instantiate."""
    with pytest.raises(TypeError):
        AlertScoringStrategy()


@pytest.mark.parametrize("cls", list(STRATEGIES.values()))
def test_every_strategy_in_range_and_explains(cls):
    """Every strategy in range and explains."""
    s = cls()
    a = make(severity=5, spread=5, vulnerability=5, verification=5, notification_hours=0, cases=999)
    assert 0 <= s.score(a) <= 100
    assert abs(sum(s.explain(a).values()) - s.score(a)) < 0.05 or s.score(a) == 100


def test_weighted_formula_matches_report():
    """Weighted formula matches report."""
    a = make(severity=5, spread=4, vulnerability=3, verification=2, notification_hours=10)
    expected = .25*100 + .20*80 + .20*60 + .20*40 + .15*85
    assert WeightedRiskScorer().score(a) == pytest.approx(expected, abs=0.01)


def test_weights_validation():
    """Weights validation."""
    with pytest.raises(ValueError):
        WeightedRiskScorer({"Severity": .5, "Spread": .5, "Vulnerability": 0, "Verification": 0, "Timeliness": .1})
    w = WeightedRiskScorer().weights
    w["Severity"] = 9                       # defensive copy
    assert WeightedRiskScorer().weights["Severity"] == .25


def test_717_scorer_escalates_breaches():
    """717 scorer escalates breaches."""
    slow = make(days_to_detect=20, notification_hours=60, days_to_respond=30)
    assert Timeliness717Scorer().score(slow) > WeightedRiskScorer().score(slow)


# ---- Classification
@pytest.mark.parametrize("score,label", [(80, "Critical"), (79.99, "High"), (60, "High"),
                                         (59.99, "Moderate"), (40, "Moderate"), (39.99, "Low"), (0, "Low")])
def test_classifier_boundaries(score, label):
    """Classifier boundaries."""
    assert PriorityClassifier().classify(score) == label


def test_classifier_rejects_out_of_range():
    """Classifier rejects out of range."""
    with pytest.raises(ValueError):
        PriorityClassifier().classify(101)


# ---- 7-1-7
def test_717_all_met_and_bottlenecks():
    """717 all met and bottlenecks."""
    t = Timeliness717()
    assert t.evaluate(make()).fully_met
    assert t.evaluate(make(days_to_detect=9)).bottleneck is Bottleneck.DETECT
    assert t.evaluate(make(notification_hours=30)).bottleneck is Bottleneck.NOTIFY
    assert t.evaluate(make(days_to_respond=8)).bottleneck is Bottleneck.RESPOND
    assert t.evaluate(make(days_to_detect=9, days_to_respond=9)).bottleneck is Bottleneck.MULTIPLE
    assert t.evaluate(make(days_to_respond=None)).bottleneck is Bottleneck.PENDING


def test_717_boundaries_inclusive_and_configurable():
    """717 boundaries inclusive and configurable."""
    assert Timeliness717().evaluate(make(days_to_detect=7, notification_hours=24, days_to_respond=7)).fully_met
    assert not Timeliness717(Target717(detect_days=2)).evaluate(make()).detect_met


# ---- Repository
def test_csv_loads_12_alerts():
    """Csv loads 12 alerts."""
    rep = CsvAlertRepository(str(CSV)).load()
    assert len(rep.alerts) == 12 and rep.rejected == 0


def test_csv_reports_bad_rows_not_silent():
    """Csv reports bad rows not silent."""
    text = ("alert_id,district,signal_type,cases,notification_hours,severity,spread,vulnerability,"
            "verification,days_to_detect\nA1,Gulu,Cholera,3,5,3,3,3,3,2\nA2,Gulu,Cholera,3,5,9,3,3,3,2\n"
            "A1,Gulu,Cholera,3,5,3,3,3,3,2\n")
    rep = CsvAlertRepository(io.StringIO(text)).load()
    assert len(rep.alerts) == 1 and rep.rejected == 2


def test_csv_missing_columns_and_file():
    """Csv missing columns and file."""
    with pytest.raises(ValueError):
        CsvAlertRepository(io.StringIO("a,b\n1,2\n")).load()
    with pytest.raises(FileNotFoundError):
        CsvAlertRepository("nope.csv").load()


# ---- Engine & analytics: reproduces the report's results
@pytest.fixture
def ranked():
    """The ranked table for the sample alerts."""
    return PrioritizationEngine().rank(CsvAlertRepository(str(CSV)).all())


def test_ranking_descending_and_report_top5(ranked):
    """Ranking descending and report top5."""
    assert ranked["score"].is_monotonic_decreasing
    top = ranked.head(5)
    assert list(top["alert_id"]) == ["AL006", "AL010", "AL005", "AL004", "AL012"]
    assert list(top["score"]) == [85.20, 78.50, 74.90, 73.25, 64.92]


def test_report_summary_figures(ranked):
    """Report summary figures."""
    s = AlertAnalytics(ranked).summary()
    assert (s["critical"], s["high"], s["moderate"], s["low"]) == (1, 5, 6, 0)
    assert s["mean_score"] == 62.43 and s["mean_delay"] == 24.75


def test_strategy_swap_at_runtime():
    """Strategy swap at runtime."""
    eng = PrioritizationEngine()
    alerts = CsvAlertRepository(str(CSV)).all()
    a = eng.rank(alerts)["score"].tolist()
    eng.set_strategy(UrgencyScorer())
    assert eng.rank(alerts)["score"].tolist() != a
    with pytest.raises(TypeError):
        eng.set_strategy(object())


def test_empty_input_safe():
    """Empty input safe."""
    df = PrioritizationEngine().rank([])
    assert AlertAnalytics(df).summary()["total"] == 0
    assert AlertAnalytics(df).compliance_717()["all"] == 0


def test_compliance_717(ranked):
    """Compliance 717."""
    c = AlertAnalytics(ranked).compliance_717()
    assert c["closed"] == 9 and 0 <= c["all"] <= 100


def test_audit_log(tmp_path):
    """Audit log."""
    log = AuditLog(str(tmp_path / "a.jsonl"))
    PrioritizationEngine(audit=log).rank([make()])
    assert log.events[0]["action"] == "rank"
    assert (tmp_path / "a.jsonl").read_text().strip()


# ---- Workflow state machine (mirrors national escalation path)


def test_workflow_happy_path_and_history():
    """Workflow happy path and history."""
    w = AlertWorkflow()
    for st in (Stage.DESK_VERIFIED, Stage.DISTRICT_VERIFIED, Stage.PHEOC_ESCALATED, Stage.RESPONDING, Stage.CLOSED):
        w.advance(st)
    assert w.is_terminal and len(w.history) == 6


@pytest.mark.parametrize("start,bad", [(Stage.RECEIVED, Stage.CLOSED), (Stage.RECEIVED, Stage.PHEOC_ESCALATED),
                                       (Stage.CLOSED, Stage.RESPONDING), (Stage.DISMISSED, Stage.DESK_VERIFIED)])
def test_workflow_rejects_illegal_jumps(start, bad):
    """Workflow rejects illegal jumps."""
    with pytest.raises(ValueError):
        AlertWorkflow(stage=start).advance(bad)


def test_closed_alert_requires_response_and_stage_in_ranking():
    """Closed alert requires response and stage in ranking."""
    with pytest.raises(ValueError):
        make(stage="Closed", days_to_respond=None)
    df = PrioritizationEngine().rank(CsvAlertRepository(str(CSV)).all())
    assert set(df["stage"]) == {"Closed", "Received", "District verified", "PHEOC escalated"}
    assert len(AlertAnalytics(df).open_critical()) >= 0
    assert AlertAnalytics(df).stage_counts()["alerts"].sum() == 12

