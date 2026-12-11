"""Plain-language wording for the people and steps in the case workflow.

Everything here is text and lookup tables. Keeping it in one file means the wording of the whole app can be reviewed
(and translated) without touching any screen code.
"""
from __future__ import annotations

from typing import NamedTuple

from ghs.cases import Role
from ghs.domain import Stage


class RoleInfo(NamedTuple):
    """Everything the screens need to show one role, so the same icon and name appear everywhere."""

    svg: str            # icon drawn inside pages (a key of icons.ICONS)
    material: str       # matching Material icon for Streamlit's menu (a member of icons.MATERIAL_ICONS)
    title: str          # name shown to users
    blurb: str          # one-sentence description of the job


ROLE_META = {
    Role.COMMUNITY: RoleInfo("megaphone", "campaign", "Community member", "Tell us about a health concern in your area. No names or phone numbers needed."),
    Role.CALL_DESK: RoleInfo("phone", "call", "Call desk", "Check new reports are real, then pass them to the district team."),
    Role.DISTRICT: RoleInfo("pin", "location_on", "District team", "Check reports on the ground, decide if it is a threat, escalate, respond and close."),
    Role.LAB: RoleInfo("flask", "science", "Laboratory", "Record the result of sample tests for cases the district has confirmed."),
    Role.PHEOC: RoleInfo("siren", "crisis_alert", "Regional emergency centre", "Support districts on escalated alerts and help finish the response."),
    Role.ADMIN: RoleInfo("shield", "admin_panel_settings", "Administrator", "Create and review staff accounts. Takes no part in handling cases."),
    Role.ANALYST: RoleInfo("bar", "monitoring", "Command centre", "See every alert ranked by urgency and measure how fast we are."),
}

# The six steps of the journey, in order: (who, step title, short description)
_STEPS = [(Role.COMMUNITY, "1. Community reports", "Anyone can send a concern"),
          (Role.CALL_DESK, "2. Call desk checks", "Is it real? First assessment"),
          (Role.DISTRICT, "3. District verifies", "Checks on the ground, decides"),
          (Role.LAB, "4. Lab tests", "Sample results"),
          (Role.PHEOC, "5. Regional centre", "Supports big or complex events"),
          (Role.ANALYST, "6. Command centre", "Ranks alerts, tracks 7-1-7")]
# Same steps with each role's icon attached: (role, icon, title, description)
JOURNEY = [(r, ROLE_META[r].svg, t, d) for r, t, d in _STEPS]

# After a case reaches a stage, who works on it next? (shown in the "Saved" message)
NEXT_OWNER = {Stage.RECEIVED: "the Call desk",
              Stage.DESK_VERIFIED: "the District team",
              Stage.DISTRICT_VERIFIED: "the District team (start the response or escalate)",
              Stage.PHEOC_ESCALATED: "the Regional emergency centre",
              Stage.RESPONDING: "the District team or Regional emergency centre (to close)",
              Stage.CLOSED: "no one. The case is finished",
              Stage.DISMISSED: "no one. The case is closed as not a threat"}

# Action key -> sentence used in a case's history ("what has happened so far")
ACTION_VERB = {"desk_verify": "Checked the report and passed it to the district",
               "desk_dismiss": "Closed it as not a health threat",
               "district_verify": "Confirmed it after checking on the ground",
               "district_dismiss": "Closed it as not a health threat",
               "escalate": "Escalated it to the regional emergency centre",
               "start_response": "Started the response",
               "close": "Finished the response and closed it",
               "lab_result": "Recorded a laboratory result"}

# Words for the 1-5 ratings (index 0 = rating 1). Staff pick words; the model stores numbers.
SEVERITY = ["Mild", "Moderate", "Serious", "Very serious", "Life-threatening"]
SPREAD = ["Very unlikely", "Unlikely", "Possible", "Likely", "Very likely"]
VULNERABILITY = ["Very low", "Low", "Medium", "High", "Very high"]
