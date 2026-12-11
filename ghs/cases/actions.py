"""Actions people can take on a case (Command pattern) and who may take them (permission policy).

Each action is a small class. Adding a new step to the national process means adding a class, not editing a big if/else.
"""
from __future__ import annotations

from abc import ABC
from collections.abc import Sequence
from datetime import datetime

from ..domain import Stage
from .model import AlertCase, Assessment, CaseEvent, LabResult, PrivacyGuard, Role

S = Stage


class CaseAction(ABC):  # noqa: B024 - declarative base: subclasses only set class attributes
    """One thing a person can do to a case (Command pattern). Subclasses only fill in the class attributes below:
    who may do it (roles), from which stages, which stage it leads to, and whether a note or extra input is needed.
    """
    key = ""
    label = ""
    help = ""
    icon = "check"
    roles: frozenset[Role] = frozenset()
    from_stages: frozenset[Stage] = frozenset()
    to_stage: Stage | None = None          # None = records information without moving the stage
    requires_note = False
    needs_assessment = False
    needs_lab = False

    def available(self, role: Role, case: AlertCase) -> bool:
        """Can this role do this action to this case right now?"""
        return role in self.roles and case.stage in self.from_stages and self._extra(case)

    def _extra(self, case: AlertCase) -> bool:
        """Extra rule a subclass can add (default: none)."""
        return True

    def apply(self, case: AlertCase, role: Role, now: datetime, note: str = "",
              assessment: Assessment | None = None, lab: LabResult | None = None) -> CaseEvent:
        """Check the rules, update the case and return the event that records what happened.

        Raises PermissionError if the role may not do this, ValueError if a required note/input is missing or the note holds personal data.
        """
        # rule 1: this role may do this action at this stage
        if not self.available(role, case):
            raise PermissionError(f"{role.value} cannot '{self.label}' a case that is '{case.stage.value}'")
        # rule 2: notes must not hold personal contact details
        note = PrivacyGuard.check(note or "")
        # rule 3: some actions need a short reason
        if self.requires_note and not note:
            raise ValueError("Please add a short note explaining this decision")
        if self.needs_assessment and assessment is None:
            raise ValueError("Please complete the assessment")
        if self.needs_lab and lab is None:
            raise ValueError("Please choose a lab result")
        # save the officer's ratings or the lab result on the case
        if assessment is not None and self.needs_assessment:
            case.assessment = assessment
        if lab is not None and self.needs_lab:
            case.lab = lab
        # record who did what, when, and the stage change
        event = CaseEvent(now, role, self.key, case.stage, self.to_stage or case.stage, note)
        # recording the event also moves the workflow to the next stage
        case.record(event)
        self._after(case, now)
        return event

    def _after(self, case: AlertCase, now: datetime) -> None:
        """Hook for side effects (e.g. stamping the response-complete time). Default: none."""
        return None


class DeskVerify(CaseAction):
    """Call desk confirms the report looks real and records a first assessment."""
    key, label, icon = "desk_verify", "Confirm the report is real and pass it to the district", "phone"
    help = "You called the reporter back and the report looks genuine. Give a first assessment."
    roles, from_stages, to_stage = frozenset({Role.CALL_DESK}), frozenset({S.RECEIVED}), S.DESK_VERIFIED
    needs_assessment = True


class DeskDismiss(CaseAction):
    """Call desk closes a report that is not a health threat."""
    key, label, icon = "desk_dismiss", "Close as not a health threat", "x"
    help = "The report is a duplicate, a joke or not a public-health concern."
    roles, from_stages, to_stage = frozenset({Role.CALL_DESK}), frozenset({S.RECEIVED}), S.DISMISSED
    requires_note = True


class DistrictVerify(CaseAction):
    """District team confirms the threat after checking on the ground."""
    key, label, icon = "district_verify", "Confirm after checking on the ground", "pin"
    help = "The district team has checked the report. Update the assessment with what you found."
    roles, from_stages, to_stage = frozenset({Role.DISTRICT}), frozenset({S.DESK_VERIFIED}), S.DISTRICT_VERIFIED
    needs_assessment = True


class DistrictDismiss(CaseAction):
    """District team closes a report that turned out not to be a threat."""
    key, label, icon = "district_dismiss", "Close as not a health threat", "x"
    help = "After checking, this is not a public-health threat."
    roles, from_stages, to_stage = frozenset({Role.DISTRICT}), frozenset({S.DESK_VERIFIED, S.DISTRICT_VERIFIED}), S.DISMISSED
    requires_note = True


class Escalate(CaseAction):
    """District team passes a large or complex event up to the regional emergency centre."""
    key, label, icon = "escalate", "Escalate to the regional emergency centre", "siren"
    help = "This needs more support than the district can give."
    roles, from_stages, to_stage = frozenset({Role.DISTRICT}), frozenset({S.DISTRICT_VERIFIED}), S.PHEOC_ESCALATED
    requires_note = True


class StartResponse(CaseAction):
    """Start the early response (investigation, isolation, advice to the community)."""
    key, label, icon = "start_response", "Start the response", "activity"
    help = "Begin early response actions: isolation, samples, contact tracing, community messages."
    roles = frozenset({Role.DISTRICT, Role.PHEOC})
    from_stages, to_stage = frozenset({S.DISTRICT_VERIFIED, S.PHEOC_ESCALATED}), S.RESPONDING


class CloseCase(CaseAction):
    """Finish the response and close the case (stamps the response-complete time)."""
    key, label, icon = "close", "Finish the response and close", "check-circle"
    help = "Early response actions are complete. Say what was done."
    roles, from_stages, to_stage = frozenset({Role.DISTRICT, Role.PHEOC}), frozenset({S.RESPONDING}), S.CLOSED
    requires_note = True

    def _after(self, case: AlertCase, now: datetime) -> None:
        """Stamp the moment the response was completed (used for the 7-1-7 respond interval)."""
        case.response_completed_at = now


class RecordLabResult(CaseAction):
    """Laboratory records a sample result. The stage does not change; the result raises or lowers confidence."""
    key, label, icon = "lab_result", "Record a laboratory result", "search"
    help = "Enter what the sample test showed. A positive result raises confidence in the alert."
    roles = frozenset({Role.LAB})
    from_stages = frozenset({S.DISTRICT_VERIFIED, S.PHEOC_ESCALATED, S.RESPONDING})
    to_stage = None
    needs_lab = True


class PermissionPolicy:
    """Single place that answers 'who may do what'. The UI asks it; it never hard-codes roles."""

    def __init__(self, actions: Sequence[CaseAction] | None = None) -> None:
        """Use the given actions, or every standard action when none are given."""
        # the standard actions, in the order people meet them
        self._actions: list[CaseAction] = list(actions) if actions else [
            DeskVerify(), DeskDismiss(), DistrictVerify(), DistrictDismiss(), Escalate(),
            StartResponse(), CloseCase(), RecordLabResult()]

    def get(self, key: str) -> CaseAction:
        """Find an action by its key, e.g. 'desk_verify'."""
        # look through the list for the matching key
        for a in self._actions:
            if a.key == key:
                return a
        raise KeyError(f"Unknown action '{key}'")

    def actions_for(self, role: Role, case: AlertCase) -> list[CaseAction]:
        """The actions this role may take on this case (empty list = nothing to do)."""
        return [a for a in self._actions if a.available(role, case)]

    def inbox(self, role: Role, cases: Sequence[AlertCase]) -> list[AlertCase]:
        """The cases that have at least one action for this role, i.e. the role's to-do list."""
        return [c for c in cases if self.actions_for(role, c)]
