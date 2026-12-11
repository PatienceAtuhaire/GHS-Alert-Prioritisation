"""Build the course presentation (docs/presentation/GHS-Course-Presentation-Atuhaire-Patience.pptx), organised by the marking rubric.

Run:  python tools/build_academic_deck.py
Rubric areas used as the structure: OOP implementation (30), functionality (30), code quality (15), UI and usability (10),
plus the report and documentation. Speaker notes hold what to say on each slide.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_kit import *  # noqa: E402,F403
from deck_kit import DEMO, FIGURES, HERE, PITCH, prs, trim  # noqa: E402,F401

FIG = FIGURES


def table(slide, x, y, w, rows, col_w, size=12.5, row_h=0.55):
    """Simple table: first row is the header."""
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    tbl = shape.table
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(BRAND if i == 0 else ("FFFFFF" if i % 2 else "EEF6F5"))
            tf = cell.text_frame
            tf.word_wrap = True
            tf.paragraphs[0].text = ""
            run = tf.paragraphs[0].add_run()
            run.text = val
            run.font.name, run.font.size, run.font.bold = FONT, Pt(size), i == 0 or j == 0
            run.font.color.rgb = rgb("FFFFFF" if i == 0 else INK)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return tbl


# ============================================================ 1. title
s = new_slide("", narration=(
    "Good day. My project is the GHS Alert Prioritisation Model: an object-oriented Python system that ranks public-health alerts, "
    "explains every score, and measures response speed against the 7-1-7 target. I will follow the marking areas: design, functionality, code quality and usability."), dark=True)
box(s, 0, 0, 0.35, 7.5, fill=BRAND, shape=MSO_SHAPE.RECTANGLE)
text(s, 1.0, 1.2, 11, 0.5, "CSC8101  OBJECT-ORIENTED PROGRAMMING WITH PYTHON  |  FINAL PROJECT", 15, True, "7FD1CC")
text(s, 1.0, 1.9, 11.3, 1.9, ["GHS Alert Prioritisation Model", "Global Health Security"], 44, True, "FFFFFF", spacing=1.0)
text(s, 1.0, 4.1, 11, 1.0, "An object-oriented decision-support dashboard that ranks public-health alerts and measures them against the 7-1-7 target.", 19, False, "CFE7E5")
text(s, 1.0, 5.6, 11, 0.9, ["Atuhaire Patience   |   Access No. B41629   |   Reg. No. S26M19/059", "MSc Data Science and Analytics, Uganda Christian University", "GitHub: github.com/PatienceAtuhaire/GHS-Alert-Prioritisation"], 15, False, "9CC7C4", spacing=1.3)

# ============================================================ 2. problem, aim, objectives
s = new_slide("Problem, aim and objectives", "Why the project exists and what it set out to do.", (
    "Surveillance teams receive many signals but have no consistent, explainable way to decide which to review first. When a response is slow, "
    "it is unclear whether time was lost at detection, notification or response. The aim is a reusable, transparent component that fixes both. Five objectives follow from that."))
card(s, 0.6, 1.8, 5.6, 2.2, "The problem", "Manual triage is hard to standardise and cannot say why one alert outranks another. Delays cannot be traced to a stage.", CRIT, 17, 14)
card(s, 0.6, 4.2, 5.6, 2.3, "The aim", "A reusable Python OOP system that prioritises alerts with transparent criteria and presents them in an interactive dashboard.", BRAND, 17, 14)
box(s, 6.5, 1.8, 6.25, 4.7, fill="FFFFFF", line=LINE)
text(s, 6.8, 1.9, 5.8, 0.5, "Objectives", 18, True, BRAND)
text(s, 6.8, 2.5, 5.7, 4.0, ["1  Design an OOP architecture for alerts, scoring, storage and governance.",
                             "2  Implement three swappable scoring models.",
                             "3  Evaluate every alert against 7-1-7 and name the bottleneck.",
                             "4  Validate input, rank, and explain every score in a dashboard.",
                             "5  Test correctness, modularity and error handling."], 14.5, False, INK, spacing=1.35)

# ============================================================ 3. background
s = new_slide("Background: early warning and 7-1-7", "The domain gives each OOP principle a real job to do.", (
    "The WHO describes early warning as rapid detection of signals and alert management as verification, risk assessment and characterisation. "
    "The 7-1-7 target from Resolve to Save Lives gives a measurable benchmark: detect within seven days, notify within one, respond within seven. "
    "The domain also suits OOP: one clear entity, several interchangeable algorithms, a data boundary and a coordinating engine."))
for i, (n, h, b, c) in enumerate([("7", "days to detect", "from emergence of the threat to detection", BRAND), ("1", "day to notify", "from detection to telling health authorities", ORANGE),
                                  ("7", "days to respond", "from notification to completing the early response", GREEN)]):
    x = 0.6 + i * 4.12
    box(s, x, 1.85, 3.95, 2.3, fill="FFFFFF", line=LINE)
    text(s, x, 1.95, 3.95, 1.0, n, 54, True, c, PP_ALIGN.CENTER)
    text(s, x, 2.9, 3.95, 0.4, h, 17, True, INK, PP_ALIGN.CENTER)
    text(s, x + 0.2, 3.4, 3.55, 0.7, b, 13, False, MUTED, PP_ALIGN.CENTER)
box(s, 0.6, 4.45, 12.14, 2.1, fill=TINT)
text(s, 0.9, 4.55, 11.6, 0.4, "Why this domain suits OOP", 17, True, BRAND)
text(s, 0.9, 5.05, 11.6, 1.4, ["One clear entity (Alert)  |  several interchangeable algorithms (scoring)  |  a data boundary (repositories)  |  a coordinating engine",
                              "Sources: WHO early warning and alert guidance [2], [3]; Resolve to Save Lives 7-1-7 [4]."], 14.5, False, INK, spacing=1.3)

# ============================================================ 4. architecture
s = new_slide("System architecture", "Layers depend on abstract contracts, never on each other's details.", (
    "The system is layered. Presentation is a Streamlit app. Beside it sit the accounts layer for sign-in and the case service layer with its permission policy and store. "
    "A bridge feeds either CSV data or live cases to the prioritisation engine, which uses the scoring strategy, classifier, analytics and audit log. "
    "At the bottom is the domain: the frozen Alert and the workflow state machine. Because the engine knows only abstract types, a scoring model or data source can change without touching the dashboard."))
picture(s, FIG / "arch.png", 0.6, 1.7, 8.2, 5.1)
card(s, 9.1, 1.8, 3.65, 1.5, "Separation", "UI, accounts, cases, scoring, analytics and domain are separate packages.", BRAND, 15, 12)
card(s, 9.1, 3.45, 3.65, 1.5, "Abstract boundaries", "Strategy, repository and store interfaces are ABCs.", ORANGE, 15, 12)
card(s, 9.1, 5.1, 3.65, 1.6, "Tested core", "The ghs package has no Streamlit code, so it is tested on its own.", GREEN, 15, 12)

# ============================================================ 5. OOP principles (30 marks)
s = new_slide("OOP implementation: the five principles", "Rubric area: OOP implementation (30).", (
    "Each principle appears where it does real work. Encapsulation: Alert is a frozen dataclass that validates itself, so an invalid alert cannot exist. "
    "Abstraction: scoring, repositories and case actions are abstract base classes. Inheritance: three scorers share one base class. "
    "Polymorphism: the engine accepts any strategy, and a live-case adapter is a second kind of repository. "
    "Composition: the seven one seven scorer wraps another scorer instead of copying it."))
table(s, 0.6, 1.75, 12.14, [
    ["Principle", "Where it is implemented", "Benefit"],
    ["Encapsulation", "Alert: frozen dataclass; __post_init__ rejects bad values. Weights returned as a copy.", "An invalid Alert cannot exist"],
    ["Abstraction", "AlertScoringStrategy, AlertRepository, CaseRepository, CaseAction, UserRepository (ABCs)", "Callers depend on contracts"],
    ["Inheritance", "Weighted, Urgency and 7-1-7 scorers; Csv, Sqlite, Json stores extend their bases", "Shared interface, no duplication"],
    ["Polymorphism", "engine.set_strategy(any scorer); CaseAlertRepository feeds live cases like a CSV", "New model = new class only"],
    ["Composition", "Timeliness717Scorer holds a base scorer; the engine holds scorer, classifier, evaluator, audit", "Behaviour assembled from parts"]],
    [2.2, 6.4, 3.54], 12.5, 0.78)
text(s, 0.6, 6.5, 12, 0.4, "Design patterns: Strategy, Command, Facade, Adapter, State machine.", 13.5, True, BRAND)

# ============================================================ 5b. where the OOP lives
s = new_slide("Where the OOP lives in the code", "Every principle can be found in a named file.", (
    "This slide shows where to look. Encapsulation is in the domain package: Alert is frozen and validates itself. "
    "Abstraction is the abstract base classes in scoring, repository and cases. Inheritance is the three scorers and eight case actions. "
    "Polymorphism is the engine accepting any scorer, so the dashboard can swap models at runtime. Composition is the seven one seven scorer wrapping another scorer."))
table(s, 0.6, 1.75, 12.14, [
    ["Principle", "File", "What to look for"],
    ["Encapsulation", "ghs/domain/alert.py", "Frozen Alert; __post_init__ rejects bad values"],
    ["Abstraction", "ghs/scoring/base.py, ghs/repository/repository.py, ghs/cases/actions.py", "ABCs with @abstractmethod"],
    ["Inheritance", "ghs/scoring/strategies.py, ghs/cases/actions.py", "3 scorers and 8 case actions extend a base"],
    ["Polymorphism", "ghs/prioritisation/engine.py", "set_strategy(any scorer) changes the ranking"],
    ["Composition", "ghs/scoring/strategies.py (Timeliness717Scorer)", "Wraps another scorer and adds 5 points per miss"]],
    [2.2, 5.6, 4.34], 12.5, 0.66)
text(s, 0.6, 6.35, 12, 0.5, "Same engine call, different result:  engine.set_strategy(WeightedRiskScorer())  >>  engine.set_strategy(UrgencyScorer())", 13.5, True, BRAND)

# ============================================================ 6. strategy pattern
s = new_slide("Strategy pattern: swappable scoring", "One contract, three interchangeable models.", (
    "The strategy pattern is the heart of the design. AlertScoringStrategy defines score, name, describe and explain. "
    "The weighted risk scorer, the urgency scorer and the seven one seven scorer all honour it. The last one wraps another scorer and adds five points for every missed target, "
    "which is composition. A user can switch model or change weights in the dashboard at runtime, and every model explains its score factor by factor."))
picture(s, FIG / "classes.png", 0.6, 1.7, 7.6, 5.1)
card(s, 8.5, 1.8, 4.25, 1.55, "Weighted risk", "0.25 S + 0.20 P + 0.20 V + 0.20 Q + 0.15 T, weights adjustable and validated.", BRAND, 15, 12)
card(s, 8.5, 3.5, 4.25, 1.55, "Urgency", "Severity, case volume, delay pressure and spread for rapid triage.", ORANGE, 15, 12)
card(s, 8.5, 5.2, 4.25, 1.55, "Risk + 7-1-7", "Weighted risk plus 5 points per missed 7-1-7 interval.", CRIT, 15, 12)

# ============================================================ 8. functionality
s = new_slide("Functionality and results", "Rubric area: functionality (30).", (
    "On the twelve synthetic alerts the weighted model produces one critical, five high and six moderate alerts, with a mean score of sixty two point four three and a mean notification delay of twenty four point seven five hours, "
    "matching the reference prototype. Against 7-1-7, seventy five percent of alerts were detected in time, fifty percent notified in time, and sixty seven percent of finished responses were on time. "
    "Only forty four percent of finished alerts met all three targets, and the dashboard names notification as the biggest slowdown."))
picture(s, FIG / "results.png", 0.6, 1.7, 6.0, 3.3)
picture(s, FIG / "717.png", 6.75, 1.7, 6.0, 3.3)
for i, (n, l, c) in enumerate([("1 / 5 / 6", "Critical / High / Moderate", CRIT), ("62.43", "mean risk score", BRAND), ("24.75 h", "mean notification delay", ORANGE), ("44%", "of finished alerts met all 3 targets", GREEN)]):
    stat(s, 0.6 + i * 3.1, 5.25, 2.95, n, l, c)
text(s, 0.6, 6.78, 12, 0.3, "Synthetic data: results show the method works and reproduce the reference prototype; they are not real surveillance findings.", 11, False, MUTED)

# ============================================================ 9. UI
s = new_slide("User interface and usability", "Rubric area: UI and usability (10).", (
    "The interface is a grouped top menu. People sign in once and see only their own work screen, while the community pages are open to everyone. "
    "Every screen shows a journey strip marking where the current role sits, an inbox with the oldest case first, and plain-word ratings instead of numbers. "
    "The command centre has four tabs, including a score explanation, and validation gives friendly messages rather than errors."))
picture(s, trim("calldesk"), 0.6, 1.7, 4.0, 3.5)
picture(s, trim("command"), 4.75, 1.7, 4.0, 3.5)
picture(s, trim("explain"), 8.9, 1.7, 3.85, 3.5)
text(s, 0.6, 5.25, 4.0, 0.4, "Call desk inbox", 12.5, True, BRAND, PP_ALIGN.CENTER)
text(s, 4.75, 5.25, 4.0, 0.4, "Command centre", 12.5, True, BRAND, PP_ALIGN.CENTER)
text(s, 8.9, 5.25, 3.85, 0.4, "Why this score?", 12.5, True, BRAND, PP_ALIGN.CENTER)
box(s, 0.6, 5.75, 12.14, 1.05, fill=TINT)
text(s, 0.8, 5.8, 11.8, 1.0, "Grouped navigation  |  role-based screens  |  plain-language ratings  |  explainable scores  |  friendly validation  |  consistent meaningful icons  |  colours reserved for meaning", 13.5, False, INK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

# ============================================================ 10. code quality
s = new_slide("Code quality and testing", "Rubric area: code quality (15).", (
    "The code has type hints and docstrings throughout, explicit exceptions with clear messages, and no business logic in the dashboard. "
    "One hundred and thirty five automated tests pass, with ninety seven percent coverage of the core package. The linter and the type checker report no problems. "
    "Tests cover invalid input, boundaries, the workflow state machine, permissions, privacy, password hashing and lock-out, both storage back ends, and every screen run in a headless browser."))
stat(s, 0.6, 1.8, 2.85, "139", "automated tests passing")
stat(s, 3.65, 1.8, 2.85, "97%", "coverage of the core package", GREEN)
stat(s, 6.7, 1.8, 2.85, "0", "lint (ruff) errors", ORANGE)
stat(s, 9.75, 1.8, 3.0, "0", "type (mypy) errors", CRIT)
table(s, 0.6, 3.6, 12.14, [
    ["Failure case", "How it is handled"],
    ["Invalid value in a CSV row", "Row rejected with its line number; other rows still load"],
    ["Missing columns or unreadable file", "ValueError naming the columns; dashboard shows a message"],
    ["Illegal workflow jump or wrong role", "ValueError or PermissionError; the case is not changed"],
    ["Phone number or e-mail typed into text", "Rejected by PrivacyGuard before anything is saved"],
    ["Repeated wrong passwords", "Account locked for five minutes; same message for unknown users"]],
    [4.6, 7.54], 12.5, 0.5)

# ============================================================ 11. limitations & future
s = new_slide("Limitations and future work", "An honest view of the prototype.", (
    "This is a prototype. The data are synthetic, the weights, thresholds and five point escalation are illustrative and need expert validation, "
    "sign-in is basic with no password reset or two step verification, and SQLite suits a pilot rather than a large deployment. "
    "Future work includes a hosted database, stronger authentication, integration with national health information systems such as DHIS2, SMS intake, calibration on historical outcomes, map views and automated accessibility testing."))
card(s, 0.6, 1.85, 5.95, 4.7, "Limitations", "Synthetic data; results reproduce a reference prototype by construction.\n\nWeights, thresholds and the 5-point escalation are illustrative.\n\nBasic sign-in (no password reset or two-step verification).\n\nSQLite suits a pilot, not a large multi-server deployment.\n\nNo geography, disease-specific thresholds or live integration.", CRIT, 18, 14)
card(s, 6.8, 1.85, 5.95, 4.7, "Future work", "Hosted database with backups.\n\nStronger authentication.\n\nDHIS2 adapter and intake from the national reporting system.\n\nSMS notification and map visualisation.\n\nCalibrate weights on historical outcomes; time-series anomaly detection as a new strategy.", GREEN, 18, 14)

# ============================================================ 12. conclusion
s = new_slide("Conclusion", "What the project delivers against the brief.", (
    "To conclude: the project demonstrates all five OOP principles in a working system that ranks alerts transparently and measures them against the 7-1-7 target. "
    "It meets the brief with a modular architecture, data processing, visualisation, algorithmic logic, an interactive interface, tests and error handling. "
    "It remains a prototype, and operational use would need validated indicators and stronger security. Thank you. I welcome your questions."))
card(s, 0.6, 1.85, 3.9, 2.6, "OOP", "Five principles, five patterns, abstract contracts and modular packages, each traceable to a file.", BRAND, 18, 14)
card(s, 4.72, 1.85, 3.9, 2.6, "Working system", "Three scoring models, 7-1-7 evaluation, case workflow, accounts, SQLite and an explainable dashboard.", ORANGE, 18, 14)
card(s, 8.84, 1.85, 3.9, 2.6, "Quality", "139 tests, 97% coverage, ruff and mypy clean, with errors handled and explained.", GREEN, 18, 14)
box(s, 0.6, 5.85, 12.14, 0.9, fill=BRAND)
text(s, 0.6, 5.85, 12.14, 0.9, "Thank you.  Questions welcome.", 22, True, "FFFFFF", PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

# ============================================================ 13. references
s = new_slide("References (IEEE)", "", (
    "These are the sources used in the report and this presentation."))
refs = ["[1] Uganda Christian University, \"CSC8101: OOP with Python Project Guidelines, Advent 2026,\" 2026.",
        "[2] World Health Organization, \"Early warning alert and response (EWAR) in emergencies: an operational guide,\" WHO, Geneva, 2023.",
        "[3] World Health Organization, \"Alert and response,\" WHO, 2026.",
        "[4] Resolve to Save Lives, \"The 7-1-7 target,\" resolvetosavelives.org (accessed 2026).",
        "[5] Gavi, \"In Uganda a new epidemic alert system is helping fight mpox,\" gavi.org (accessed 2026).",
        "[6] DHIS2, \"Uganda Ebola response,\" dhis2.org (accessed 2026).",
        "[7] Uganda Red Cross Society, \"National Alert Management Framework workshop,\" redcrossug.org (accessed 2026).",
        "[8] Ministry of Health Uganda, \"Uganda Health Alert System,\" alerts.health.go.ug (accessed Dec. 2026).",
        "[9] Python Software Foundation, \"Classes,\" Python 3 Documentation, 2026.",
        "[10] W. McKinney, Python for Data Analysis, 3rd ed. Sebastopol, CA, USA: O'Reilly Media, 2022.",
        "[11] Streamlit and pandas documentation, 2026."]
text(s, 0.6, 1.4, 12.1, 5.4, refs, 14, False, INK, spacing=1.3)

out = PITCH / "GHS-Course-Presentation-Atuhaire-Patience.pptx"
prs.save(out)
print("saved", out, len(prs.slides), "slides")
