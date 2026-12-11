"""7-1-7 timeliness model (Resolve to Save Lives, endorsed by WHO).

Detect within 7 days of emergence, notify within 1 day of detection,
complete early response within 7 days of notification.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .alert import Alert


class Bottleneck(str, Enum):
    """Which 7-1-7 step went wrong (or MULTIPLE / PENDING / NONE)."""
    NONE = "None - all targets met"
    DETECT = "Detection"
    NOTIFY = "Notification"
    RESPOND = "Response"
    MULTIPLE = "Multiple intervals"
    PENDING = "Response pending"


@dataclass(frozen=True)
class Target717:
    """Configurable benchmark (defaults are the global 7-1-7 targets)."""
    detect_days: float = 7
    notify_hours: float = 24
    respond_days: float = 7


@dataclass(frozen=True)
class Result717:
    """The verdict for one alert: did it meet each of the three targets, and where is the bottleneck?"""
    alert_id: str
    detect_met: bool
    notify_met: bool
    respond_met: bool | None       # None while the response is open
    bottleneck: Bottleneck
    total_days: float | None       # emergence -> response complete

    @property
    def fully_met(self) -> bool:
        """True only when all three targets were met (a response still open does not count)."""
        return self.detect_met and self.notify_met and self.respond_met is True


class Timeliness717:
    """Evaluates alerts against a :class:`Target717`."""

    def __init__(self, target: Target717 = Target717()) -> None:
        """Use the given 7-1-7 targets (defaults: 7 days, 24 hours, 7 days)."""
        self.target = target

    def evaluate(self, alert: Alert) -> Result717:
        """Compare one alert with the targets and name the bottleneck."""
        t = self.target
        # did each step meet its target? True means on time
        d = alert.days_to_detect <= t.detect_days
        n = alert.notification_hours <= t.notify_hours
        # None means the response is still open
        resp = alert.days_to_respond
        r = None if resp is None else resp <= t.respond_days
        # a step counts as missed only when it is known to be late (an open response is not "missed" yet)
        missed = [name for name, ok in
                  ((Bottleneck.DETECT, d), (Bottleneck.NOTIFY, n), (Bottleneck.RESPOND, r is not False)) if not ok]
        # name the bottleneck: several late steps, one late step, still waiting, or all on time
        if len(missed) > 1:
            b = Bottleneck.MULTIPLE
        elif missed:
            b = missed[0]
        elif r is None:
            b = Bottleneck.PENDING
        else:
            b = Bottleneck.NONE
        # total time from emergence to the end of the response, in days
        total = None if resp is None else alert.days_to_detect + alert.notification_hours / 24 + resp
        return Result717(alert.alert_id, d, n, r, b, total)
