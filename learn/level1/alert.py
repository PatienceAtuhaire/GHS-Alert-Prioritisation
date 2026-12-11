"""STEP 1: ENCAPSULATION. An object protects its own rules.

Read this file first. It is about 30 lines of real logic.
The full project's version is ghs/domain/alert.py (same idea, more fields).
"""
from dataclasses import dataclass


@dataclass(frozen=True)          # frozen = once created, nobody can change it
class Alert:
    """One public-health alert, for example 'suspected cholera in Gulu'."""

    alert_id: str
    district: str
    cases: int                   # how many people are affected
    severity: int                # 1 (mild) to 5 (very serious)
    notification_hours: float    # hours from detection until health authorities were told

    def __post_init__(self) -> None:
        """Runs automatically when an Alert is created. Bad data is refused here, so an invalid Alert can never exist."""
        if not self.alert_id.strip() or not self.district.strip():
            raise ValueError("alert_id and district cannot be blank")
        if self.cases < 0:
            raise ValueError(f"cases cannot be negative, got {self.cases}")
        if not 1 <= self.severity <= 5:
            raise ValueError(f"severity must be 1 to 5, got {self.severity}")
        if self.notification_hours < 0:
            raise ValueError(f"notification_hours cannot be negative, got {self.notification_hours}")


if __name__ == "__main__":       # run:  python alert.py
    good = Alert("A1", "Gulu", cases=12, severity=4, notification_hours=30)
    print("created:", good)
    try:
        Alert("A2", "Gulu", cases=-5, severity=4, notification_hours=3)
    except ValueError as error:
        print("refused:", error)
    try:
        good.cases = 99                                  # frozen: this is not allowed
    except Exception as error:
        print("cannot change:", type(error).__name__)
