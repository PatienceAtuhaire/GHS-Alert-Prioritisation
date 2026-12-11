"""Build the business pitch deck (docs/presentation/GHS-Pitch-Deck.pptx) and the narration script (tools/demo/narration.json).

Run:  python tools/build_deck.py
Screenshots come from tools/demo/*.png (taken by tools/shoot_cdp.py). The same narration is used as speaker notes
and as the voice-over of the demo video.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_kit import *  # noqa: E402,F403
from deck_kit import DEMO, HERE, NARRATION, PITCH, prs, trim  # noqa: E402,F401

# ================================================================ 1. title
s = new_slide("", narration=(
    "Hello, and thank you for your time. This is the GHS Alert Prioritisation Model, a system that helps health teams "
    "find the most dangerous disease signals first, and respond before a small problem becomes an outbreak."), dark=True)
box(s, 0, 0, 0.35, 7.5, fill=BRAND, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.0, 1.7, 11, 0.5, "GLOBAL HEALTH SECURITY", 16, True, "7FD1CC")
text(s, 1.0, 2.2, 11.3, 1.6, ["Find the dangerous signals first.", "Respond on time."], 46, True, "FFFFFF", spacing=1.0)
text(s, 1.0, 4.2, 10.5, 1.0, "GHS Alert Prioritisation Model: from a community rumour to a closed response, ranked, explained and measured against the 7-1-7 target.",
     19, False, "CFE7E5")
box(s, 1.0, 5.6, 4.6, 0.55, fill=BRAND)
text(s, 1.0, 5.6, 4.6, 0.55, "Pitch deck and live demo", 15, True, "FFFFFF", PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
text(s, 1.0, 6.7, 11, 0.4, "Presented by Atuhaire Patience  |  MSc Data Science and Analytics, Uganda Christian University  |  Synthetic data", 12, False, "9CC7C4")

# ================================================================ 2. problem
s = new_slide("Outbreaks grow while the signal waits in a queue",
              "Early warning fails in the gaps between people, not for lack of reports.", (
    "Every outbreak starts as a rumour: a few sick children, unusual deaths, sick animals. Today those reports arrive by phone, "
    "SMS and word of mouth. They pile up in different inboxes, nobody ranks them, and the team that should act first is often the "
    "last to hear. Every day lost makes a response harder and more expensive."))
card(s, 0.6, 1.9, 3.9, 2.35, "Scattered", "Reports arrive by phone, SMS, paper and word of mouth, in different places, with no single view.", ORANGE)
card(s, 4.72, 1.9, 3.9, 2.35, "Unranked", "Staff decide what to chase by gut feeling. A deadly signal can sit behind a minor one.", CRIT)
card(s, 8.84, 1.9, 3.9, 2.35, "Unmeasured", "Nobody can say how fast the system really is, so delays are never fixed.", AMBER)
box(s, 0.6, 4.6, 12.14, 2.1, fill=TINT)
text(s, 0.9, 4.75, 11.6, 0.5, "The yardstick the world already uses: 7-1-7", 20, True, BRAND)
text(s, 0.9, 5.3, 11.6, 1.3, ["Detect a threat within 7 days.   Notify health authorities within 1 day.   Complete the early response within 7 days.",
                              "The target is clear. What is missing is a working tool that applies it to every single alert."], 15.5, False, INK, spacing=1.2)

# ================================================================ 3. solution
s = new_slide("One system from first report to closed response",
              "A transparent flow where every alert has an owner, a rank and a clock.", (
    "Our answer is one connected system. A community member reports a concern in plain language. The call desk checks it. "
    "The district team verifies it, the lab records results, and the regional emergency centre supports big events. "
    "A command centre ranks every alert by urgency and shows whether the 7-1-7 target is being met."))
steps = [("1", "Community", "Reports a concern in plain words. No names or phone numbers."),
         ("2", "Call desk", "Checks it is real and gives a first assessment."),
         ("3", "District", "Verifies on the ground, escalates, responds, closes."),
         ("4", "Laboratory", "Records sample results that raise or lower confidence."),
         ("5", "Regional centre", "Supports large or complex events."),
         ("6", "Command centre", "Ranks every alert and tracks 7-1-7.")]
for i, (n, head, body) in enumerate(steps):
    x = 0.6 + i * 2.05
    box(s, x, 2.0, 1.9, 3.1, fill="FFFFFF", line=LINE)
    circ = box(s, x + 0.7, 2.2, 0.5, 0.5, fill=BRAND, shape=MSO_SHAPE.OVAL)
    text(s, x + 0.7, 2.2, 0.5, 0.5, n, 16, True, "FFFFFF", PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, x + 0.05, 2.85, 1.8, 0.4, head, 15, True, INK, PP_ALIGN.CENTER)
    text(s, x + 0.12, 3.3, 1.66, 1.7, body, 12, False, MUTED, PP_ALIGN.CENTER)
box(s, 0.6, 5.5, 12.14, 1.2, fill=TINT)
text(s, 0.9, 5.6, 11.6, 1.0, ["Each role sees only its own work and only the actions it is allowed to take.",
                              "Every action is recorded, so every case has a complete, auditable history."], 16, False, INK, spacing=1.25)

# ================================================================ 4. product: community + desk
s = new_slide("Built for the people who actually use it",
              "Plain language for communities. A focused inbox for staff.", (
    "On the left is the community screen. Anyone can report a concern in two minutes, and the system refuses phone numbers and e-mail addresses, "
    "so no personal data is ever stored. On the right is a staff desk. Each role gets an inbox with the oldest case first, "
    "a clear next step, and a progress strip that shows exactly where the case is in the journey."))
picture(s, trim("report"), 0.6, 1.75, 6.0, 4.55)
picture(s, trim("calldesk"), 6.75, 1.75, 6.0, 4.55)
text(s, 0.6, 6.4, 6.0, 0.4, "Community report form", 13, True, BRAND, PP_ALIGN.CENTER)
text(s, 6.75, 6.4, 6.0, 0.4, "Call desk inbox (synthetic data)", 13, True, BRAND, PP_ALIGN.CENTER)

# ================================================================ 5. command centre
s = new_slide("The command centre: what needs attention first",
              "Every alert scored, ranked and checked against 7-1-7.", (
    "This is the command centre. The cards show how many alerts are critical or high. The chart ranks districts by risk. "
    "Below, every alert is placed on the response pipeline, and a watch-list warns when an urgent alert has not yet reached the regional emergency centre. "
    "A manager can see in seconds where to send help."))
picture(s, trim("command"), 0.6, 1.7, 7.8, 5.2)
card(s, 8.7, 1.9, 4.05, 1.45, "Ranked by urgency", "Critical, High, Moderate, Low with plain-language meaning.", CRIT, 16, 12.5)
card(s, 8.7, 3.5, 4.05, 1.45, "Tracks the 7-1-7 clock", "Shows which step is the bottleneck: detect, notify or respond.", ORANGE, 16, 12.5)
card(s, 8.7, 5.1, 4.05, 1.45, "Escalation watch-list", "Flags urgent alerts that have not reached the regional centre.", BRAND, 16, 12.5)

# ================================================================ 6. explainable scoring
s = new_slide("Explainable, not a black box",
              "Every score can be challenged by an expert, because every point has a reason.", (
    "Trust matters in public health, so the score is fully explainable. Risk is a weighted mix of severity, spread, vulnerability, verification and timeliness. "
    "Managers can switch scoring methods or change the weights, and each alert shows exactly how many points came from each factor. "
    "The system supports human judgement. It never declares an outbreak by itself."))
box(s, 0.6, 1.8, 6.4, 4.9, fill="FFFFFF", line=LINE)
text(s, 0.9, 1.95, 5.9, 0.5, "How the standard score is built", 18, True, BRAND)
rows = [("Severity", 25, CRIT), ("Spread", 20, ORANGE), ("Vulnerability", 20, AMBER), ("Verification", 20, GREEN), ("Timeliness", 15, BRAND)]
for i, (label, pct, col) in enumerate(rows):
    y = 2.65 + i * 0.78
    text(s, 0.9, y, 1.9, 0.4, label, 14, True, INK)
    box(s, 2.8, y + 0.08, 3.6, 0.28, fill="E1ECEB")
    box(s, 2.8, y + 0.08, 3.6 * pct / 25, 0.28, fill=col)
    text(s, 6.3, y, 0.7, 0.4, f"{pct}%", 14, True, INK, PP_ALIGN.RIGHT)
text(s, 0.9, 6.35, 6.0, 0.3, "Risk = 0.25 S + 0.20 P + 0.20 V + 0.20 Q + 0.15 T", 11.5, False, MUTED)
card(s, 7.3, 1.8, 5.45, 1.5, "Three scoring methods", "Weighted risk, Urgency for rapid triage, and Risk + 7-1-7 which adds 5 points for each missed target.", BRAND, 16, 13)
card(s, 7.3, 3.45, 5.45, 1.5, "Adjustable by the user", "Change the weights or the 7-1-7 limits and the ranking updates instantly.", ORANGE, 16, 13)
card(s, 7.3, 5.1, 5.45, 1.6, "Decision support only", "A score is not a diagnosis. Priority bands: Critical 80+, High 60+, Moderate 40+, Low below 40.", CRIT, 16, 13)

# ================================================================ 7. trust
s = new_slide("Privacy, accountability and safety by design",
              "Built to be trusted by communities, clinicians and ministries alike.", (
    "Trust is designed in. The system rejects phone numbers and e-mail addresses at the door. Every action is written to an append-only audit log. "
    "Only the administrator, created first, can add accounts. Roles can only take the actions the permission policy allows, and a case can only move along legal steps. "
    "Public tracking shows stages and dates only, never internal notes or scores."))
items = [("No personal data", "Names, phone numbers and e-mails are rejected, so contact data never reaches scoring or storage.", GREEN),
         ("Audit trail", "Every report, action and ranking run is logged with a time stamp.", BRAND),
         ("Admin-first accounts", "The administrator is created first and alone creates accounts. Hashed passwords, lock-out, and one policy for who may do what.", ORANGE),
         ("Legal workflow only", "A state machine blocks illegal jumps, for example closing a case that was never verified.", CRIT),
         ("Safe public tracking", "Reporters see stage and date only. Notes and scores stay internal.", BRAND),
         ("Human in the loop", "Scores guide people. They never trigger an outbreak declaration by themselves.", AMBER)]
for i, (h, b, c) in enumerate(items):
    card(s, 0.6 + (i % 3) * 4.12, 1.85 + (i // 3) * 2.45, 3.95, 2.25, h, b, c, 17, 13.5)

# ================================================================ 9. value and model
s = new_slide("Who benefits and how it could be offered",
              "A proposed model for discussion. Figures are to be agreed in a pilot.", (
    "Who benefits? Ministries of health get faster, fairer prioritisation. District teams get a clear inbox. "
    "Partners and donors get evidence of how fast the system is. We propose a simple model: a free community reporting layer, "
    "a licence for the response and command centre, and optional support for integration and training. Pricing would be agreed after a pilot."))
card(s, 0.6, 1.85, 3.9, 2.4, "Ministries of health", "Rank threats consistently and show progress against 7-1-7 to leadership.", BRAND)
card(s, 4.72, 1.85, 3.9, 2.4, "District and regional teams", "A clear inbox, next step and history for every case.", ORANGE)
card(s, 8.84, 1.85, 3.9, 2.4, "Partners and donors", "Evidence of speed and bottlenecks, ready for review.", GREEN)
box(s, 0.6, 4.55, 12.14, 2.2, fill=TINT)
text(s, 0.9, 4.65, 11, 0.45, "Proposed offering", 18, True, BRAND)
text(s, 0.9, 5.15, 3.7, 1.5, ["Community layer", "Free report and track pages, for reach and trust."], 14, False, INK, spacing=1.15)
text(s, 4.9, 5.15, 3.7, 1.5, ["Response suite", "Role desks and command centre, licensed per region."], 14, False, INK, spacing=1.15)
text(s, 8.9, 5.15, 3.7, 1.5, ["Integration and training", "Data feeds, set-up and staff training as services."], 14, False, INK, spacing=1.15)

# ================================================================ 10. roadmap
s = new_slide("From prototype to pilot", "An honest view of today and a practical path forward.", (
    "This is a working prototype on synthetic data, and we are open about its limits. Real sign-in is built, with an administrator who creates every account, "
    "cases are stored in a file, and the thresholds need expert validation. The roadmap fixes these in stages: a secure pilot in one region, "
    "then live channels such as SMS, and finally integration with national health information systems."))
road = [("Today", "Working prototype", ["Admin-created accounts and roles", "SQLite database", "Explainable ranking", "7-1-7 tracking"], BRAND),
        ("Pilot", "One region, 3 months", ["Password reset and 2-step sign-in", "Hosted database and backups", "Expert-validated thresholds", "User feedback"], ORANGE),
        ("Scale", "Live channels", ["SMS and hotline intake", "Maps and alerts", "Multi-language screens", "Offline-friendly use"], GREEN),
        ("National", "System integration", ["Link to national health systems", "Reports for leadership", "Training programme", "Continuous review"], CRIT)]
for i, (when, head, pts, col) in enumerate(road):
    x = 0.6 + i * 3.1
    box(s, x, 1.95, 2.95, 0.6, fill=col)
    text(s, x, 1.95, 2.95, 0.6, when, 18, True, "FFFFFF", PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    box(s, x, 2.55, 2.95, 3.6, fill="FFFFFF", line=LINE)
    text(s, x + 0.15, 2.7, 2.65, 0.5, head, 15, True, INK)
    text(s, x + 0.15, 3.25, 2.65, 2.8, ["- " + p for p in pts], 13.5, False, MUTED, spacing=1.35)
text(s, 0.6, 6.4, 12, 0.5, "Known limits today: basic sign-in (no password reset), single-file database, synthetic data, thresholds not yet clinically validated.", 12.5, False, MUTED)

# ================================================================ 11. ask
s = new_slide("", narration=(
    "To close: the target is already agreed worldwide. What teams need is a tool that applies it to every alert. "
    "We are looking for a pilot partner, expert reviewers to validate the thresholds, and feedback from real users. "
    "Thank you. We would be glad to show you the live system."), dark=True)
box(s, 0, 0, 0.35, 7.5, fill=BRAND, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.0, 1.2, 11, 0.5, "NEXT STEPS", 16, True, "7FD1CC")
text(s, 1.0, 1.7, 11.3, 1.4, "Let us pilot it with you.", 46, True, "FFFFFF")
asks = [("A pilot partner", "One region or district team to test the full flow."),
        ("Expert reviewers", "Public-health specialists to validate priority thresholds."),
        ("Real user feedback", "Call desk, district and community testers.")]
for i, (h, b) in enumerate(asks):
    x = 1.0 + i * 3.8
    box(s, x, 3.6, 3.6, 2.0, fill="0E5A5E", line="1F7A7C")
    text(s, x + 0.2, 3.75, 3.2, 0.5, h, 18, True, "FFFFFF")
    text(s, x + 0.2, 4.35, 3.2, 1.2, b, 14, False, "CFE7E5")
text(s, 1.0, 6.2, 11.3, 0.5, "Thank you. Live demonstration available on request.", 18, False, "9CC7C4")

out = PITCH / "GHS-Pitch-Deck.pptx"
prs.save(out)
(DEMO / "narration.json").write_text(json.dumps(NARRATION, indent=1), encoding="utf-8")
print("saved", out, len(prs.slides), "slides")
