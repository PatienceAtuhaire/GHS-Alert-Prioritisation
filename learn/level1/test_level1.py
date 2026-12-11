"""Tests for Level 1. Run:  python -m pytest -q   (from this folder). Reading tests is a great way to learn what code promises."""
import dataclasses

import pytest
from alert import Alert
from engine import Engine
from scorers import CaseVolumeScorer, LatePenaltyScorer, ScoringStrategy, SeverityScorer


def make(cases=10, severity=3, hours=5.0, district="Gulu") -> Alert:
    """Build a valid Alert, changing only the fields a test cares about."""
    return Alert("A1", district, cases, severity, hours)


def test_encapsulation_bad_values_are_refused():
    """Encapsulation bad values are refused."""
    for bad in ({"cases": -1}, {"severity": 0}, {"severity": 6}, {"hours": -2}, {"district": " "}):
        with pytest.raises(ValueError):
            make(**bad)


def test_encapsulation_alert_cannot_be_changed():
    """Encapsulation alert cannot be changed."""
    alert = make()
    with pytest.raises(dataclasses.FrozenInstanceError):
        alert.cases = 99


def test_abstraction_contract_cannot_be_created_directly():
    """Abstraction contract cannot be created directly."""
    with pytest.raises(TypeError):
        ScoringStrategy()


def test_inheritance_scorers_follow_the_contract():
    """Inheritance scorers follow the contract."""
    assert isinstance(SeverityScorer(), ScoringStrategy)
    assert SeverityScorer().score(make(severity=5)) == 100
    assert CaseVolumeScorer().score(make(cases=80)) == 100          # capped at 100


def test_composition_adds_penalty_only_when_late():
    """Composition adds penalty only when late."""
    base = SeverityScorer()
    wrapped = LatePenaltyScorer(base)
    assert wrapped.score(make(severity=2, hours=30)) == base.score(make(severity=2)) + 5
    assert wrapped.score(make(severity=2, hours=3)) == base.score(make(severity=2))


def test_polymorphism_same_engine_different_ranking():
    """Polymorphism same engine different ranking."""
    alerts = [make(cases=40, severity=2, district="Many"), make(cases=2, severity=5, district="Severe")]
    engine = Engine(SeverityScorer())
    assert engine.rank(alerts)[0][0].district == "Severe"
    engine.set_strategy(CaseVolumeScorer())
    assert engine.rank(alerts)[0][0].district == "Many"


def test_engine_rejects_things_that_are_not_scorers():
    """Engine rejects things that are not scorers."""
    with pytest.raises(TypeError):
        Engine(SeverityScorer()).set_strategy("not a scorer")
