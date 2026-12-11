"""CaseService: the one entry point the screens use. Screens never touch storage or rules directly."""
from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta

from ..domain import Alert, Stage
from ..governance import AuditLog
from ..repository import AlertRepository, LoadReport
from .actions import PermissionPolicy
from .model import AlertCase, Assessment, LabResult, Role, local_date, utcnow
from .store import CaseRepository

PUBLIC_STAGE_TEXT: dict[Stage, str] = {
    Stage.RECEIVED: "We have your report and a health worker will check it.",
    Stage.DESK_VERIFIED: "Your report was checked and passed to the district health team.",
    Stage.DISTRICT_VERIFIED: "The district team has confirmed the concern.",
    Stage.PHEOC_ESCALATED: "The regional emergency centre is supporting the district.",
    Stage.RESPONDING: "A response is under way.",
    Stage.CLOSED: "The response is finished. Thank you for reporting.",
    Stage.DISMISSED: "The team reviewed your report and it is not a public-health threat. Thank you for reporting.",
}


class CaseService:
    """The single entry point the screens use (Facade): submit and track reports, list inboxes, perform actions.

    It hides storage, permissions and audit logging so screens never touch them directly.
    """
    def __init__(self, repo: CaseRepository, audit: AuditLog | None = None,
                 clock: Callable[[], datetime] = utcnow, policy: PermissionPolicy | None = None) -> None:
        """Keep the store, audit log, clock and permission policy. The clock can be replaced in tests."""
        self._repo, self._audit, self._clock = repo, audit, clock
        self.policy = policy or PermissionPolicy()

    # ---- community -------------------------------------------------
    def submit(self, *, signal_type: str, description: str, region: str, district: str, cases: int, onset: date,
               subcounty: str = "", setting: str = "", channel: str = "Web form") -> AlertCase:
        """Save a new community report and return it (with its RPT-0001 style reference)."""
        # creating the case checks the report (no personal data, valid dates)
        case = AlertCase(case_id=self._repo.next_id(), signal_type=signal_type, description=description, region=region,
                         district=district.strip(), subcounty=subcounty.strip(), setting=setting, channel=channel,
                         cases=int(cases), onset=onset, received_at=self._clock())
        self._repo.save(case)
        self._log("report_received", case=case.case_id, district=case.district)
        return case

    def track(self, case_id: str) -> dict:
        """What the public may see: stage and dates only. Never internal notes or scores."""
        # forgiving lookup: ignore spaces and capital letters
        case = self._repo.get(case_id.strip().upper())
        # the public sees only stages and dates, never internal notes or scores
        steps = [{"stage": Stage.RECEIVED, "at": case.received_at}] + \
                [{"stage": e.to_stage, "at": e.at} for e in case.events if e.changes_stage]
        return {"case_id": case.case_id, "stage": case.stage, "message": PUBLIC_STAGE_TEXT[case.stage],
                "district": case.district, "signal": case.signal_type, "steps": steps}

    # ---- staff -----------------------------------------------------
    def cases(self) -> list[AlertCase]:
        """All cases, newest first."""
        # newest first
        return sorted(self._repo.all(), key=lambda c: c.received_at, reverse=True)

    def get(self, case_id: str) -> AlertCase:
        """One case by reference."""
        return self._repo.get(case_id)

    def inbox(self, role: Role) -> list[AlertCase]:
        """The cases waiting for this role."""
        return self.policy.inbox(role, self.cases())

    def perform(self, case_id: str, role: Role, action_key: str, note: str = "",
                assessment: Assessment | None = None, lab: LabResult | None = None, actor: str = "") -> AlertCase:
        """Carry out an action as a role, save the case and write the audit log. Returns the updated case."""
        case = self._repo.get(case_id)
        # the action object checks the rules, so this method does not need to
        action = self.policy.get(action_key)
        # if a rule is broken this raises an error and nothing is saved
        action.apply(case, role, self._clock(), note, assessment, lab)
        self._repo.save(case)
        self._log("case_action", case=case_id, role=role.value, actor=actor, step=action_key, stage=case.stage.value)
        return case

    # ---- analytics bridge -------------------------------------------
    def alerts(self) -> list[Alert]:
        """Every case that has an assessment, converted to a scorable Alert."""
        now = self._clock()
        # cases without an assessment give None and are left out
        return [a for a in (c.to_alert(now) for c in self.cases()) if a is not None]

    def awaiting_assessment(self) -> int:
        """How many cases have no first assessment yet (so cannot be scored)."""
        return sum(1 for c in self.cases() if c.assessment is None and c.stage is not Stage.DISMISSED)

    # ---- demo ------------------------------------------------------
    def seed_samples(self) -> int:
        """Adds a handful of sample community rumours (no personal data) so the screens can be tried at once."""
        # five made-up reports with no personal data, for trying the screens
        today = local_date(self._clock())
        samples = [("Viral haemorrhagic fever signal", "Kigezi", "Kisoro", 4, 3, "Several people with bleeding and high fever, one died yesterday."),
                   ("Suspected cholera", "Ankole", "Mbarara", 25, 2, "Many people with watery diarrhoea and vomiting after a funeral gathering."),
                   ("Unusual deaths", "Bugisu", "Mbale", 6, 5, "Six deaths in one village in a week with similar signs."),
                   ("Suspected measles", "Acholi", "Gulu", 9, 6, "Children with rash and fever at the same primary school."),
                   ("Suspected anthrax", "Bunyoro", "Hoima", 3, 4, "Cattle died suddenly and people who handled the meat have skin sores.")]
        # each one goes through the normal submit(), so it is checked like a real report
        for sig, region, district, n, days_ago, text in samples:
            self.submit(signal_type=sig, description=text, region=region, district=district, cases=n,
                        onset=today - timedelta(days=days_ago), setting="Community / village", channel="SMS (6767)")
        return len(samples)

    def _log(self, action: str, **details) -> None:
        """Write to the audit log if one is configured."""
        if self._audit:
            self._audit.record(action, **details)


class CaseAlertRepository(AlertRepository):
    """Lets the existing prioritisation engine read live cases exactly like it reads a CSV (polymorphism)."""

    def __init__(self, service: CaseService) -> None:
        """Remember the service whose cases will be presented as alerts."""
        self._service = service

    def load(self) -> LoadReport:
        """Return the live cases as alerts, in the same form a CSV load returns."""
        return LoadReport(alerts=self._service.alerts())
