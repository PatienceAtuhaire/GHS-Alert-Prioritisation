"""Tests for the community-report -> triage -> verify -> confirm -> respond workflow."""
from datetime import datetime, timedelta, timezone

import pytest

from ghs.cases import (
    Assessment,
    CaseAlertRepository,
    CaseService,
    InMemoryCaseRepository,
    JsonCaseRepository,
    LabResult,
    PermissionPolicy,
    PrivacyGuard,
    Role,
)
from ghs.domain import Stage
from ghs.prioritisation import AlertAnalytics, PrioritizationEngine


class Clock:
    """Controllable clock so 7-1-7 intervals are exact in tests."""
    def __init__(self):
        """Start the fake clock at a fixed moment."""
        self.now = datetime(2026, 11, 10, 8, 0, tzinfo=timezone.utc)

    def __call__(self):
        """Return the fake time."""
        return self.now

    def advance(self, **kw):
        """Move the fake clock forward."""
        self.now += timedelta(**kw)


@pytest.fixture
def clock():
    """A fake clock the test can move forward."""
    return Clock()


@pytest.fixture
def svc(clock):
    """A CaseService using the fake clock and in-memory storage."""
    return CaseService(InMemoryCaseRepository(), clock=clock)


def report(svc, **kw):
    """A valid report for tests to submit."""
    base = dict(signal_type="Suspected cholera", description="Many people with watery diarrhoea after a funeral.",
                region="Ankole", district="Mbarara", cases=12, onset=(datetime(2026, 11, 10).date() - timedelta(days=3)))
    base.update(kw)
    return svc.submit(**base)


A = Assessment(severity=4, spread=4, vulnerability=3)


# ---- privacy
@pytest.mark.parametrize("text", ["call me on 0701234567", "ring +256 701 234 567 now", "mail john@example.com"])
def test_privacy_guard_rejects_contact_details(text):
    """Privacy guard rejects contact details."""
    with pytest.raises(ValueError):
        PrivacyGuard.check(text)


def test_privacy_guard_allows_normal_numbers():
    """Privacy guard allows normal numbers."""
    assert PrivacyGuard.check("12 cases and 3 deaths in 2 days") == "12 cases and 3 deaths in 2 days"


def test_report_with_phone_number_is_rejected(svc):
    """Report with phone number is rejected."""
    with pytest.raises(ValueError):
        report(svc, description="Contact the chief on 0772 123 456")


# ---- intake validation
def test_submit_assigns_reference_and_received_stage(svc):
    """Submit assigns reference and received stage."""
    c = report(svc)
    assert c.case_id == "RPT-0001" and c.stage is Stage.RECEIVED
    assert report(svc).case_id == "RPT-0002"


@pytest.mark.parametrize("bad", [dict(description="  "), dict(district=" "), dict(cases=-1),
                                 dict(onset=datetime(2026, 12, 25).date())])
def test_submit_rejects_bad_input(svc, bad):
    """Submit rejects bad input."""
    with pytest.raises(ValueError):
        report(svc, **bad)


def test_report_starting_today_is_accepted_near_midnight_utc(clock):
    """Regression: 'today' picked in local time must never be rejected as 'in the future' because UTC is a day behind."""
    from ghs.cases.model import local_date
    clock.now = datetime(2026, 11, 10, 23, 30, tzinfo=timezone.utc)
    svc = CaseService(InMemoryCaseRepository(), clock=clock)
    c = svc.submit(signal_type="Unusual deaths", description="Three deaths in a village.", region="Bugisu", district="Mbale",
                   cases=3, onset=local_date(clock()))
    assert c.stage is Stage.RECEIVED


# ---- permissions
def test_only_call_desk_can_verify_received(svc):
    """Only call desk can verify received."""
    c = report(svc)
    pol = PermissionPolicy()
    assert [a.key for a in pol.actions_for(Role.CALL_DESK, c)] == ["desk_verify", "desk_dismiss"]
    assert pol.actions_for(Role.DISTRICT, c) == [] and pol.actions_for(Role.LAB, c) == []
    with pytest.raises(PermissionError):
        svc.perform(c.case_id, Role.DISTRICT, "desk_verify", assessment=A)


def test_dismiss_requires_a_note(svc):
    """Dismiss requires a note."""
    c = report(svc)
    with pytest.raises(ValueError):
        svc.perform(c.case_id, Role.CALL_DESK, "desk_dismiss", note="  ")
    assert svc.perform(c.case_id, Role.CALL_DESK, "desk_dismiss", note="Duplicate of RPT-0000").stage is Stage.DISMISSED


def test_verify_requires_assessment(svc):
    """Verify requires assessment."""
    c = report(svc)
    with pytest.raises(ValueError):
        svc.perform(c.case_id, Role.CALL_DESK, "desk_verify")


def test_cannot_skip_stages(svc):
    """Cannot skip stages."""
    c = report(svc)
    with pytest.raises(PermissionError):
        svc.perform(c.case_id, Role.DISTRICT, "close", note="x")
    with pytest.raises(PermissionError):
        svc.perform(c.case_id, Role.PHEOC, "start_response")


def test_lab_only_after_district_verification(svc, clock):
    """Lab only after district verification."""
    c = report(svc)
    with pytest.raises(PermissionError):
        svc.perform(c.case_id, Role.LAB, "lab_result", lab=LabResult.POSITIVE)
    svc.perform(c.case_id, Role.CALL_DESK, "desk_verify", assessment=A)
    svc.perform(c.case_id, Role.DISTRICT, "district_verify", assessment=A)
    svc.perform(c.case_id, Role.LAB, "lab_result", lab=LabResult.POSITIVE, note="Culture positive")
    assert svc.get(c.case_id).stage is Stage.DISTRICT_VERIFIED       # lab result does not move the stage
    assert svc.get(c.case_id).verification_rating == 5


# ---- full flow and 7-1-7 arithmetic
def test_full_flow_produces_exact_717_intervals(svc, clock):
    """Full flow produces exact 717 intervals."""
    c = report(svc)                                                   # onset 3 days earlier -> detect = 3 d
    assert svc.alerts() == []                                         # unassessed -> not scored yet
    clock.advance(hours=5)
    svc.perform(c.case_id, Role.CALL_DESK, "desk_verify", assessment=A)   # notify = 5 h
    clock.advance(hours=19)
    svc.perform(c.case_id, Role.DISTRICT, "district_verify", assessment=A)
    svc.perform(c.case_id, Role.DISTRICT, "escalate", note="Needs regional lab support")
    svc.perform(c.case_id, Role.PHEOC, "start_response")
    clock.advance(days=4)
    svc.perform(c.case_id, Role.PHEOC, "close", note="Isolation, samples, contact tracing and messaging done")
    alert = svc.alerts()[0]
    assert alert.stage is Stage.CLOSED and alert.days_to_detect == 3
    assert alert.notification_hours == 5.0
    assert alert.days_to_respond == pytest.approx((19 + 4 * 24) / 24, abs=0.01)   # desk-verified at hour 5, closed at hour 120
    assert alert.status.value == "Risk assessed"
    assert [e.action for e in svc.get(c.case_id).events] == ["desk_verify", "district_verify", "escalate", "start_response", "close"]


def test_unverified_alert_gets_later_as_time_passes(svc, clock):
    """Unverified alert gets later as time passes."""
    done = report(svc)
    svc.perform(done.case_id, Role.CALL_DESK, "desk_verify", assessment=A)     # verified at once: delay fixed at 0 h
    waiting = report(svc)
    clock.advance(hours=30)
    assert svc.get(done.case_id).notification_hours(clock()) == 0.0
    assert svc.get(waiting.case_id).notification_hours(clock()) == 30.0       # still unverified: delay keeps growing


def test_dismissed_cases_are_not_scored(svc):
    """Dismissed cases are not scored."""
    c = report(svc)
    svc.perform(c.case_id, Role.CALL_DESK, "desk_dismiss", note="Not a health issue")
    assert svc.alerts() == []


# ---- public tracking hides internals
def test_tracking_shows_stage_only(svc):
    """Tracking shows stage only."""
    c = report(svc)
    svc.perform(c.case_id, Role.CALL_DESK, "desk_verify", assessment=A, note="internal: reporter sounded unsure")
    t = svc.track(c.case_id.lower())
    assert t["stage"] is Stage.DESK_VERIFIED and "internal" not in str(t) and len(t["steps"]) == 2
    with pytest.raises(KeyError):
        svc.track("RPT-9999")


# ---- persistence
def test_json_roundtrip_preserves_workflow(tmp_path, clock):
    """Json roundtrip preserves workflow."""
    path = tmp_path / "cases.json"
    s1 = CaseService(JsonCaseRepository(path), clock=clock)
    c = report(s1)
    s1.perform(c.case_id, Role.CALL_DESK, "desk_verify", assessment=A, note="called back")
    s2 = CaseService(JsonCaseRepository(path), clock=clock)            # fresh service, same file
    again = s2.get(c.case_id)
    assert again.stage is Stage.DESK_VERIFIED and again.assessment == A and again.events[0].note == "called back"
    assert s2.alerts()[0].alert_id == c.case_id


def test_damaged_file_gives_clear_error(tmp_path, clock):
    """Damaged file gives clear error."""
    p = tmp_path / "cases.json"
    p.write_text("{not json")
    with pytest.raises(ValueError):
        CaseService(JsonCaseRepository(p), clock=clock).cases()


# ---- feeds the existing engine (polymorphic repository)
def test_live_cases_flow_into_prioritisation_engine(svc, clock):
    """Live cases flow into prioritisation engine."""
    assert svc.seed_samples() == 5
    for c in svc.cases():
        svc.perform(c.case_id, Role.CALL_DESK, "desk_verify", assessment=A)
    ranked = PrioritizationEngine().rank(CaseAlertRepository(svc).all())
    assert len(ranked) == 5 and ranked["score"].is_monotonic_decreasing
    assert AlertAnalytics(ranked).stage_counts().set_index("stage").loc["Desk verified", "alerts"] == 5
    assert svc.awaiting_assessment() == 0


def test_inbox_per_role(svc):
    """Inbox per role."""
    svc.seed_samples()
    assert len(svc.inbox(Role.CALL_DESK)) == 5 and svc.inbox(Role.DISTRICT) == [] and svc.inbox(Role.LAB) == []
