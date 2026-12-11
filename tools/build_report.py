"""Builds docs/report/GHS-Alert-Prioritisation-Project-Report.docx (python tools/build_report.py) (max 12 pages)."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "report")     # the report and figures live in docs/report/
FIG = os.path.join(HERE, "fig")
NAVY = RGBColor(0x0B, 0x25, 0x45)
d = Document()
s = d.sections[0]
s.page_width, s.page_height = Cm(21), Cm(29.7)
s.left_margin = s.right_margin = Cm(2.54); s.top_margin = Cm(2.2); s.bottom_margin = Cm(2.2)
FONT = "Trebuchet MS"
n = d.styles["Normal"]; n.font.name = FONT; n.font.size = Pt(12)
n.element.rPr.rFonts.set(qn("w:eastAsia"), FONT); n.element.rPr.rFonts.set(qn("w:cs"), FONT)
n.paragraph_format.space_after = Pt(4); n.paragraph_format.line_spacing = 1.5
from docx.enum.style import WD_STYLE_TYPE
_t1 = d.styles.add_style("TOC 1", WD_STYLE_TYPE.PARAGRAPH); _t1.base_style = d.styles["Normal"]
_t1.font.size = Pt(10); _t1.paragraph_format.line_spacing = 1.0; _t1.paragraph_format.space_after = Pt(0)
for _st in ("List Bullet", "Table Grid"):
    d.styles[_st].font.name = FONT

# header (project name) and footer (student details and page number)
hp = s.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
_h = hp.add_run("GHS Alert Prioritisation  |  Project Report"); _h.font.size = Pt(8)
fp = s.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Atuhaire Patience  |  Access No. B41629  |  Reg. No. S26M19/059  |  Page "); r.font.size = Pt(8)
for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    run = fp.add_run(); run.font.size = Pt(8)
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); run._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; run._r.append(e)

def shade(c, col):
    """Fill a table cell with a background colour."""
    p = c._tc.get_or_add_tcPr(); x = OxmlElement("w:shd")
    x.set(qn("w:val"), "clear"); x.set(qn("w:color"), "auto"); x.set(qn("w:fill"), col); p.append(x)

for _lvl, _size in ((1, 14), (2, 12)):                       # real Heading styles: the contents list, navigation pane and PDF bookmarks use them
    _hs = d.styles[f"Heading {_lvl}"]
    _hs.font.name = FONT; _hs.font.size = Pt(_size); _hs.font.bold = True; _hs.font.italic = False; _hs.font.color.rgb = RGBColor(0, 0, 0)
    _hs.paragraph_format.keep_with_next = True; _hs.paragraph_format.line_spacing = 1.5
    _hs.paragraph_format.space_before = Pt(6 if _lvl == 1 else 4); _hs.paragraph_format.space_after = Pt(3)
    _rf = _hs.element.rPr.rFonts
    for _a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"): _rf.attrib.pop(qn(_a), None)
    for _a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): _rf.set(qn(_a), FONT)

def H(text, lvl=1):
    """Add a heading (level 1 is numbered and upper-case, level 2 is smaller)."""
    d.add_paragraph(text.upper() if lvl == 1 else text, style=f"Heading {lvl}")

def link(paragraph, url, text):
    """Add a clickable hyperlink (blue, underlined) to a paragraph."""
    rid = d.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    for tag, val in (("w:color", "0563C1"), ("w:u", "single")):
        e = OxmlElement(tag); e.set(qn("w:val"), val); rpr.append(e)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "20"); rpr.append(sz)
    r.append(rpr); t = OxmlElement("w:t"); t.text = text; r.append(t); h.append(r); paragraph._p.append(h)

def contents():
    """A clickable table of contents (level-1 headings). Word fills in the page numbers when the fields are updated."""
    p = d.add_paragraph(); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Contents (click a line to jump to it)"); r.bold = True; r.font.size = Pt(11)
    p = d.add_paragraph(style="TOC 1")
    for kind, text in (("begin", None), ("instr", 'TOC \\o "1-1" \\h \\z \\u'), ("separate", None), ("text", "Right-click here and choose Update Field to show the contents."), ("end", None)):
        run = p.add_run()
        if kind == "instr":
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = text; run._r.append(e)
        elif kind == "text":
            run.text = text
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind); run._r.append(e)

def P(text, lead=None, italic=False):
    """Add a justified paragraph, optionally starting with a bold lead-in."""
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if lead: p.add_run(lead).bold = True
    r = p.add_run(text); r.italic = italic
    return p

def B(text, lead=None):
    """Add a bullet point, optionally starting with a bold lead-in."""
    p = d.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(1.5)
    if lead: p.add_run(lead).bold = True
    p.add_run(text)

def T(rows, widths, size=10, hdr=True):
    """Add a table from rows of text; the first row is the header."""
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.width = Cm(widths[j]); c.text = ""
            r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            c.paragraphs[0].paragraph_format.space_after = Pt(0); c.paragraphs[0].paragraph_format.line_spacing = 1.0
            if hdr and i == 0: r.bold = True; shade(c, "DCE8F5")
    d.add_paragraph().paragraph_format.space_after = Pt(0)

def F(name, caption, width=15.5):
    """Add a centred figure with an italic caption."""
    path = os.path.join(FIG, name)
    if not os.path.exists(path): return
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    c = d.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.line_spacing = 1.0; r = c.add_run(caption); r.italic = True; r.font.size = Pt(10)

def CODE(text):
    """Add a shaded block of monospaced code."""
    p = d.add_paragraph(); p.paragraph_format.left_indent = Cm(0.4); p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text); p.paragraph_format.line_spacing = 1.0; r.font.name = "Consolas"; r.font.size = Pt(9)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    pPr = p._p.get_or_add_pPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "F3F6FA"); pPr.append(sh)

# ------------------------------------------------------------------ PAGE 1
p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(0)
r = p.add_run("CSC8101: OOP with Python | Final Project Report | Advent 2026"); r.font.size = Pt(10); r.font.color.rgb = RGBColor(0x5B, 0x6B, 0x7C)
p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(0)
r = p.add_run("GHS Alert Prioritisation Model (Global Health Security)"); r.bold = True; r.font.size = Pt(16); r.font.color.rgb = NAVY
p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("An object-oriented Python dashboard that ranks public-health alerts and measures them against the 7-1-7 target").italic = True
T([["Student", "Atuhaire Patience (Access No. B41629, Reg. No. S26M19/059)", "Programme", "MSc Data Science and Analytics"],
   ["Course", "CSC8101 Object-Oriented Programming, Uganda Christian University", "Date", "December 2026"],
   ["Source code", "GitHub: https://github.com/PatienceAtuhaire/GHS-Alert-Prioritisation", "", ""]],
  [2.3, 5.6, 2.3, 5.8], hdr=False, size=10)
_cell = d.tables[0].cell(2, 1).paragraphs[0]
for _r in list(_cell.runs): _r._r.getparent().remove(_r._r)
_cell.add_run("GitHub: ").font.size = Pt(10)
link(_cell, "https://github.com/PatienceAtuhaire/GHS-Alert-Prioritisation", "github.com/PatienceAtuhaire/GHS-Alert-Prioritisation")
_merged = d.tables[0].cell(2, 1).merge(d.tables[0].cell(2, 3))          # the link takes the rest of the row
for _extra in _merged.paragraphs[1:]: _extra._p.getparent().remove(_extra._p)
contents()


H("1. Executive Summary")
P("Public-health teams receive alerts that differ in severity, spread and verification, yet they are rarely triaged in a way that is explainable or reproducible. "
  "This project delivers the GHS Alert Prioritisation Model, an object-oriented Python system that validates alert records, scores them with interchangeable strategies, "
  "classifies them as Critical, High, Moderate or Low, and presents a ranked queue in a Streamlit dashboard. It adds the 7-1-7 timeliness target (detect within 7 days, notify within 1 day, respond within 7 days) "
  "with bottleneck analysis, and a case workflow from community report to closure with role-based screens and an administrator who creates every account. "
  "On the 12-alert synthetic dataset the weighted model gives 1 Critical, 5 High and 6 Moderate alerts (mean score 62.43). 139 automated tests pass. The system is a decision-support prototype and uses synthetic data only.")
P("Keywords: ", None).runs[0].bold = True
d.paragraphs[-1].add_run("object-oriented programming, strategy pattern, public-health surveillance, early warning, 7-1-7, Streamlit, decision support.")

# ---- 2 BACKGROUND
H("2. Background and Rationale")
P("The WHO describes early warning as the rapid detection of signals that may indicate outbreaks, and alert management as verification, risk "
  "assessment and risk characterisation [2], [3]. The 7-1-7 target, developed by Resolve to Save Lives and endorsed by the WHO, gives a measurable "
  "timeliness benchmark [4]. From a software perspective the domain is a strong fit for OOP: it has a clear domain entity, several interchangeable "
  "algorithms, a data-access boundary and a coordinating engine, so each OOP principle serves a real purpose.")
P("7-1-7 sets three targets for every outbreak or public-health event: the threat is detected within 7 days of emergence, public-health authorities "
  "are notified within 1 day of detection, and early response actions are completed within 7 days of notification [4]. Early evaluations of the target found that many events missed at least one "
  "of the three intervals [4], which motivates reporting the bottleneck rather than only an overall pass or fail.", "7-1-7. ")
P("The Ministry of Health operates the Uganda Health Alert System (alerts.health.go.ug) [8]. Its public pages show an open reporting form fed by several channels (web, SMS 6767, "
  "call centre, 912, eCHIS, social media), a staged form with field-level help that describes desk verification, District Surveillance Focal Persons and Regional PHEOCs "
  "(public health emergency operations centres), and a public Ebola case-definition page. The staff back-office behind the login was not reviewed. Uganda also uses electronic IDSR on "
  "DHIS2 with threshold SMS alerts [5], [6] and has a National Alert Management Framework [7]. The national system is therefore an intake-and-routing tool; the GHS model is "
  "a prioritisation and timeliness-analytics layer that could sit behind it.", "Uganda context. ")


P("Functional Python software with data-driven decision support (Sections 6, 9-10); classes, abstraction, inheritance, encapsulation, composition and polymorphism "
  "(Sections 7-8); data processing, visualisation and algorithmic logic in a modular architecture (Sections 7, 9-10); an interactive dashboard built with an external "
  "framework (Section 11); and structured code, documentation, testing and error handling (Section 12).", "Project alignment with the brief. ")
H("3. Problem Statement")
P("Surveillance teams receive many signals (suspected cholera, measles, anthrax, unusual deaths, viral haemorrhagic fever). Without a consistent "
  "prioritisation mechanism, manual triage is hard to standardise and does not communicate why one alert should be reviewed before another. "
  "When a response is slow, it is also unclear whether time was lost at detection, notification or response. There is a need for a reusable, "
  "transparent software component that turns alert evidence into an interpretable priority score, locates timeliness bottlenecks, and keeps the "
  "scoring method replaceable as experts refine it.")
H("4. Aim")
P("To develop a reusable Python OOP decision-support system that prioritises public-health alerts using transparent risk and urgency criteria "
  "and presents the results through an interactive dashboard.")
H("5. Specific Objectives")
for t in ["Design an object-oriented architecture for alerts, repositories, scoring strategies, classification, analytics and governance.",
          "Implement a weighted risk model, an alternative urgency model and a 7-1-7 escalation model that can be swapped at runtime.",
          "Evaluate each alert against the 7-1-7 target and identify the bottleneck interval.",
          "Validate inputs, rank alerts, explain every score and present the results in a dashboard.",
          "Test the system for correctness, modularity, error handling and reproducibility."]:
    B(t)
H("6. Scope and Delimitation")
T([["Included", "Not included"],
   ["CSV alert ingestion and validation", "Direct connection to live surveillance systems"],
   ["Risk/urgency scoring, 7-1-7 and priority classification", "Automated outbreak declaration"],
   ["Ranking, district and timeliness analytics", "Clinical diagnosis or treatment decisions"],
   ["Interactive dashboard, case workflow, basic sign-in", "Hardened production security and user management"],
   ["Audit log and automated tests", "Official epidemiological thresholds or protocols"]], [8.5, 8.5])
# ------------------------------------------------------------------ 4 DESIGN
H("7. System Design and Architecture")
P("The system is layered so that presentation, domain entities, data access, scoring logic, analytics and governance are separated (Figure 1). "
  "The engine depends only on abstract types, so a scoring model or data source can change without touching the dashboard.")
H("7.1 How to read the architecture", 2)
P("Think of the system as four layers, each with one job. A layer may use the layer below it but never reaches around it, so a change in one place does not break the others.")
T([["Layer", "Question it answers", "Main parts", "Everyday picture"],
   ["1 Presentation", "What does the person see and click?", "Streamlit pages in dashboard/ (menu, forms, charts)", "The front desk"],
   ["2 Services", "Who may do what, and what happens next?", "AuthService, CaseService, PermissionPolicy, PrivacyGuard", "Reception rules and procedures"],
   ["3 Prioritisation core", "How urgent is each alert, and is it on time?", "PrioritizationEngine, scoring strategies, classifier, 7-1-7 evaluator, analytics, audit log", "The triage nurse"],
   ["4 Domain and storage", "What is an alert, and where is it kept?", "Alert, Stage and AlertWorkflow, repositories (CSV, SQLite)", "The patient file and the filing cabinet"]],
  [3.0, 4.4, 6.0, 3.6], 9.5)
F("arch.png", "Figure 1. Layered architecture of the GHS model.", 14.5)
P("Following one report through the system:", None).runs[0].bold = True
for lead, t in [("1. Report. ", "A community member submits the form; CaseService checks it (PrivacyGuard rejects phone numbers) and a CaseRepository saves it."),
                ("2. Sign-in. ", "Staff sign in through AuthService; the menu then offers only their own screen, and PermissionPolicy lists the actions they may take."),
                ("3. Action. ", "A step such as DeskVerify is a CaseAction object; the workflow moves the case to the next stage and the audit log records who did it."),
                ("4. Ranking. ", "In the command centre CaseAlertRepository turns live cases into Alerts; the engine scores them with the chosen strategy, classifies and ranks them, and the dashboard shows the result with its explanation.")]:
    B(t, lead)
F("classes.png", "Figure 2. Scoring hierarchy (Strategy pattern) and key abstractions.", 7.0)
F("cases.png", "Figure 3. Case actions (Command pattern) and the permission policy.", 8.5)
T([["Component", "Responsibility", "OOP role"],
   ["Alert", "Immutable, validated alert record; exposes timeliness_score", "Encapsulation"],
   ["AlertScoringStrategy", "Abstract contract: score(), name(), describe(), explain()", "Abstraction"],
   ["WeightedRiskScorer / UrgencyScorer", "Concrete strategies; weights validated and copied", "Inheritance"],
   ["Timeliness717Scorer", "Wraps another strategy and adds points per missed 7-1-7 interval", "Composition"],
   ["AlertWorkflow, Stage", "State machine: received > desk > district > PHEOC > response > closed; illegal jumps rejected; timestamped history", "Encapsulation"],
   ["CaseAction and subclasses", "One class per step (DeskVerify, Escalate, CloseCase, ...) with allowed roles and stages", "Command pattern, polymorphism"],
   ["PermissionPolicy, CaseService", "Single source of who may do what; one entry point for the screens", "Facade, single responsibility"],
   ["CaseRepository, CaseAlertRepository", "Case storage (SQLite, JSON or in-memory, all interchangeable); adapter feeding live cases to the engine", "Abstraction, adapter"],
   ["AuthService, UserRepository", "First-run administrator setup; only an administrator creates accounts; sign-in with salted PBKDF2 hashes and lock-out", "Abstraction, encapsulation"],
   ["Timeliness717, Target717", "Evaluates detect/notify/respond intervals; configurable targets", "Domain service"],
   ["AlertRepository, CsvAlertRepository", "Data access; returns alerts plus row-level errors (LoadReport)", "Abstraction/Inheritance"],
   ["PriorityClassifier", "Maps score to priority level; rejects out-of-range scores", "Single responsibility"],
   ["PrioritizationEngine", "Scores, classifies, evaluates 7-1-7, ranks, audits; strategy swappable", "Polymorphism"],
   ["AlertAnalytics, AuditLog", "Summary, district, 7-1-7 and bottleneck indicators; append-only log of every ranking and action", "Single responsibility"]],
  [5.0, 8.4, 3.6], 9)

# ------------------------------------------------------------------ 5 IMPLEMENTATION
H("8. Object-Oriented Programming Implementation")
T([["Principle", "How and where it is applied (file)", "Benefit"],
   ["Encapsulation", "Alert is a frozen dataclass whose __post_init__ rejects bad values (ghs/domain/alert.py). WeightedRiskScorer.weights returns a copy (ghs/scoring/strategies.py). Passwords are hidden behind hash_password (ghs/accounts/security.py).", "An invalid Alert cannot exist"],
   ["Abstraction", "AlertScoringStrategy (ghs/scoring/base.py), AlertRepository (ghs/repository/repository.py), CaseRepository and UserRepository, and CaseAction (ghs/cases/actions.py) are ABCs with @abstractmethod", "Callers depend on contracts"],
   ["Inheritance", "WeightedRiskScorer, UrgencyScorer and Timeliness717Scorer extend AlertScoringStrategy; eight actions (DeskVerify, Escalate, CloseCase, ...) extend CaseAction; Csv, Sqlite and Json stores extend their bases", "Shared interface, no duplicated plumbing"],
   ["Polymorphism", "PrioritizationEngine.set_strategy(any scorer) (ghs/prioritisation/engine.py); the dashboard picks the strategy at runtime; CaseAlertRepository feeds live cases like a CSV", "New model = new class only"],
   ["Composition", "Timeliness717Scorer holds a base scorer; the engine holds scorer, classifier, evaluator and audit log; CaseService holds a repository, policy and audit log", "Behaviour assembled from parts"]],
  [2.4, 10.2, 4.4], 10)
CODE("# Encapsulation: ghs/domain/alert.py\n"
     "@dataclass(frozen=True)\nclass Alert:\n"
     "    severity: int\n"
     "    def __post_init__(self):\n"
     "        if not 1 <= self.severity <= 5: raise ValueError('severity must be within 1-5')\n\n"
     "# Abstraction + composition: ghs/scoring\n"
     "class AlertScoringStrategy(ABC):\n"
     "    @abstractmethod\n    def score(self, alert: Alert) -> float: ...\n\n"
     "class Timeliness717Scorer(AlertScoringStrategy):   # wraps another strategy\n"
     "    def score(self, alert):\n"
     "        return min(100, self._base.score(alert) + 5 * self._missed(alert))\n\n"
     "# Polymorphism: ghs/prioritisation/engine.py\n"
     "engine.set_strategy(WeightedRiskScorer())      # same engine call ...\n"
     "engine.set_strategy(UrgencyScorer())           # ... different ranking")
P("Code quality measures: type hints and docstrings on all public classes, explicit exceptions (ValueError, TypeError, FileNotFoundError) with "
  "clear messages, no business logic in the dashboard, and a package layout (ghs/domain, scoring, prioritisation, repository, governance, accounts, cases) that mirrors the architecture.")
H("8.1 Sign-in and storage", 2)
P("The first account is always the administrator, created on a first-run setup screen; only an administrator can then create accounts (AuthService.create_account refuses anyone else) and setup refuses to run twice. "
  "Accounts sit behind a UserRepository (abstract, with in-memory and SQLite versions). Passwords are never stored: hash_password applies a random 16-byte salt and 240,000 rounds of PBKDF2-HMAC-SHA256 and verify_password compares in constant time. "
  "AuthService answers a wrong password and an unknown username identically and locks an account for five minutes after five wrong attempts. Each account has one role (administrator, call desk, district, laboratory, regional centre or analyst), "
  "and the menu offers a signed-in person only their own screen; the public pages need no account. Cases and accounts share one SQLite file with transactional rows and parameterised SQL, and the audit log records which account acted. "
  "Because the SQLite, JSON and in-memory case stores all extend CaseRepository, changing storage is one line. The system starts empty and runs on community reports; in demonstration mode (GHS_DEMO_MODE=1) the administrator can add five sample accounts with one button; a command-line tool with a hidden password prompt is the alternative.")

# ------------------------------------------------------------------ 6 METHOD
H("9. Data and Analytical Method")
P("The demonstration dataset contains 12 synthetic alerts across Ugandan districts. Each record holds cases, notification delay, four 1-5 ratings (severity, "
  "spread, vulnerability, verification) and the three 7-1-7 intervals. Real surveillance data are not used.")
P("Risk = 0.25 S + 0.20 P + 0.20 V + 0.20 Q + 0.15 T, where ratings are normalised from 1-5 to 0-100 and T = max(0, min(100, 100 - 1.5 x notification hours)). "
  "Weights are adjustable in the dashboard and must sum to 1.0.", "Weighted risk score. ")
P("0.45 severity + 0.30 case volume (capped at 50 cases) + 0.15 delay pressure + 0.10 spread, all on 0-100.", "Urgency score. ")
P("The weighted score plus 5 points for each missed 7-1-7 interval, capped at 100.", "Risk + 7-1-7 escalation. ")
P("Critical 80-100, High 60-79.99, Moderate 40-59.99, Low 0-39.99. Thresholds are illustrative and need expert validation before operational use.", "Classification. ")
P("Detect met if days to detect <= 7; notify met if hours <= 24; respond met if days to respond <= 7. Open responses are reported as pending. If one interval "
  "is missed it is the bottleneck; if several are missed the alert is flagged as multiple intervals.", "7-1-7 evaluation. ")

# ------------------------------------------------------------------ 7 RESULTS
H("10. System Results")
P("The weighted model processes 12 alerts and produces 1 Critical, 5 High, 6 Moderate and 0 Low; mean score 62.43 and mean notification delay 24.75 h, "
  "matching the reference prototype (Figure 4). Kisoro (AL006, viral haemorrhagic fever signal, score 85.20) ranks first, followed by Fort Portal (AL010, 78.50) and Mbale (AL005, 74.90).")
F("results.png", "Figure 4. Priority distribution and district risk scores (weighted strategy).", 9.5)
H("10.1 Strategy comparison", 2)
T([["Strategy", "Critical", "High", "Moderate", "Low", "Mean score", "Top 3 alerts"],
   ["Weighted risk", "1", "5", "6", "0", "62.43", "AL006, AL010, AL005"],
   ["Urgency", "0", "2", "4", "6", "46.39", "AL004, AL012, AL005"],
   ["Risk + 7-1-7 escalation", "2", "5", "5", "0", "67.43", "AL006, AL005, AL010"]], [4.2, 1.5, 1.3, 1.8, 1.2, 2.2, 4.8])
P("Swapping the strategy changes the ranking without any change to the engine, repository or dashboard. Urgency favours cholera clusters with large case "
  "counts (AL004, AL012) while the weighted model favours the high-severity, high-vulnerability signals. The 7-1-7 escalation lifts AL005 (Mbale), "
  "which missed notification and response, from third to second, showing how timeliness failures can raise review priority.")
H("10.2 7-1-7 timeliness", 2)
F("717.png", "Figure 5. 7-1-7 compliance and bottleneck distribution across the 12 alerts.", 9.5)
P("Of 12 alerts, 75% met the detection target and 50% the notification target. Of the 9 closed responses, 67% met the response target, and 44% met all three "
  "targets. Four alerts met every target, three were delayed only at notification, one only at response and four missed multiple intervals. Notification is "
  "the most common single bottleneck, which points to reporting workflow at facility or district level as the first place to intervene. "
  "These figures describe the synthetic data and are not real performance estimates.")

# ------------------------------------------------------------------ 8 DASHBOARD
H("11. Dashboard and User Experience")
P("The Streamlit application has public pages (home, how to use, report a concern, check my report) and one work screen per signed-in role: call desk, district team, laboratory, regional emergency centre, command centre, and an Accounts screen for the administrator. "
  "The community form returns a reference number and the tracking page shows stages and dates only. The call desk and district team verify, escalate, respond and close; the laboratory records sample results, which change the verification rating; the command centre has four tabs (overview, alert queue, 7-1-7 timeliness, score explanations) over the demo data or live reports.")
P("Every action is a Command object (DeskVerify, Escalate, StartResponse, CloseCase and others) held by a PermissionPolicy that states which role may take it from which stage; the screens ask the policy and never hard-code roles. Each action is timestamped, may carry a note, and is written to the audit log with the account that took it. A PrivacyGuard rejects phone numbers and e-mail addresses, so no personal contact data is stored. Live cases reach the scoring engine through CaseAlertRepository, a second implementation of the AlertRepository abstraction, so the engine is unchanged; the detect, notify and respond intervals are computed from case timestamps. The interface uses a deep-teal palette with red, amber and green reserved for priority and 7-1-7 results. Navigation is a grouped top menu (Start, Public, My work, Account) with a How to use page, waiting-case counts beside each desk, a journey strip marking where the current role sits, and a progress stepper and next-step message on every case. Every screen rendered without exceptions in a browser, and headless tests walk a report from submission to closure through all roles.")
T([["Command-centre tab", "Content"],
   ["Overview", "Six KPI cards, priority distribution, district risk chart, response pipeline and watch-list"],
   ["Alert queue", "Ranked table with score bars, priority badges, bottleneck and CSV export"],
   ["7-1-7 timeliness", "Three target gates, bottleneck chart, per-alert scorecard"],
   ["Why this score?", "Gauge and bar chart of each component's contribution for a selected alert"]], [4.2, 11.8])
F("dashboard.png", "Figure 6. Command centre overview (weighted strategy, synthetic data).", 6.0)
P("Usability decisions: priority is conveyed by text and colour (not colour alone); invalid weights show an error and fall back to defaults; rejected CSV rows are listed with line numbers; every view says scores are decision support, not diagnoses.")

# ------------------------------------------------------------------ 11 TESTING
H("12. Testing, Code Quality and Error Management")
P("A pytest suite of 139 tests (including headless screen tests) passes. It covers: rejection of invalid alerts (negative values, out-of-range ratings, booleans, blanks); immutability; timeliness bounds; the report's weighted formula; weight validation; every strategy returning 0-100 with explanations that sum to the score; classifier boundaries; 7-1-7 boundary and bottleneck logic; CSV loading and bad-row reporting; reproduction of the reference ranking; runtime strategy swap; audit logging; and the workflow state machine. "
  "A further 72 tests cover the case workflow, accounts and screens: first-run setup and the open and demonstration modes and administrator-only account creation, the privacy guard, role permissions, illegal stage skips, exact 7-1-7 intervals using an injected clock, JSON and SQLite persistence, password hashing and lock-out, the sign-in and accounts screens, public tracking that hides internal notes, live cases flowing through the same scoring engine, and every screen rendering without exceptions. Coverage of the ghs package is 97%, ruff reports no issues and mypy reports no type errors.")
T([["Failure case", "Handling"],
   ["Invalid value in a row", "Row rejected with line number; other rows still load (LoadReport)"],
   ["Missing columns or unreadable CSV", "ValueError with the missing column names; dashboard shows an error and stops"],
   ["Non-strategy object passed to engine", "TypeError from set_strategy"],
   ["Weights not summing to 1.0", "ValueError in the model; dashboard falls back to defaults with a warning"],
   ["Empty dataset", "Analytics return zeros; no crash"]], [6.0, 11.0])

# ------------------------------------------------------------------ 12 DISCUSSION
H("13. Discussion")
P("The central design decision is separating the scoring strategy from the engine. A validated model can be replaced or extended, as the third strategy shows, "
  "without rewriting the rest of the application. Explainable components make a high score challengeable by an expert, which matters in public-health decisions.")
H("14. Limitations")
for t in ["The dataset is synthetic and its results reproduce a reference prototype by construction.",
          "Weights, thresholds and the 5-point escalation are illustrative and need expert validation.",
          "Sign-in is basic (no password reset or two-step verification); SQLite suits a pilot, not a large multi-server deployment.",
          "The model ignores geography and disease-specific thresholds and has no live integration.",
          "A risk score is a decision-support indicator and must not trigger an outbreak declaration or clinical action."]:
    B(t)
H("15. Future Enhancements")
for t in ["Hosted database with backups, password reset and two-step sign-in.",
          "DHIS2 adapter and an intake adapter for the national reporting system; SMS notification.",
          "Calibrate disease-specific weights on historical alert outcomes.",
          "Time-series anomaly detection, map visualisation and automated reporting."]:
    B(t)

# ------------------------------------------------------------------ 13 CONCLUSION
H("16. Conclusion")
P("The GHS model demonstrates encapsulation, abstraction, inheritance, polymorphism and composition in a working system that ranks alerts transparently, measures them against "
  "the 7-1-7 target. It satisfies the CSC8101 brief with a modular architecture, "
  "data processing, visualisation, algorithmic logic, an interactive interface, tests and error handling. It remains a prototype: operational use would need approved "
  "indicators, validation against historical data, security controls and formal governance.")

H("17. References — IEEE Style")
for r in ["[1] Uganda Christian University, \"CSC8101: OOP with Python Project Guidelines, Advent 2026,\" Dept. of Computing and Technology, 2026.",
          "[2] World Health Organization, \"Early warning alert and response (EWAR) in emergencies: an operational guide,\" WHO, Geneva, 2023.",
          "[3] World Health Organization, \"Alert and response,\" WHO, 2026.",
          "[4] Resolve to Save Lives, \"The 7-1-7 target,\" resolvetosavelives.org (accessed 2026).",
          "[5] Gavi, \"In Uganda a new epidemic alert system is helping fight mpox,\" gavi.org (accessed 2026).",
          "[6] DHIS2, \"Uganda Ebola response,\" dhis2.org (accessed 2026).",
          "[7] Uganda Red Cross Society, \"National Alert Management Framework workshop,\" redcrossug.org (accessed 2026).",
          "[8] Ministry of Health Uganda, \"Uganda Health Alert System,\" alerts.health.go.ug (public pages, accessed Dec. 2026).",
          "[9] Python Software Foundation, \"Classes,\" Python 3 Documentation, 2026.",
          "[10] W. McKinney, Python for Data Analysis, 3rd ed. Sebastopol, CA, USA: O'Reilly Media, 2022.",
          "[11] Streamlit and pandas documentation, 2026."]:
    p = d.add_paragraph(r); p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0; p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for run in p.runs: run.font.size = Pt(9)

OUT = os.path.join(HERE, "GHS-Alert-Prioritisation-Project-Report.docx")
d.save(OUT)
print("saved")

# fill in the contents page numbers using Word (skipped quietly where Word is not installed)
import subprocess
_ps = ('$w=New-Object -ComObject Word.Application; $w.Visible=$false; $doc=$w.Documents.Open("%s"); '
       '$doc.Fields.Update() | Out-Null; $doc.TablesOfContents.Item(1).Update(); $doc.Save(); '
       'Write-Output ("pages: " + $doc.ComputeStatistics(2)); $doc.Close($false); $w.Quit()' % OUT)
try:
    print(subprocess.run(["powershell", "-NoProfile", "-Command", _ps], capture_output=True, text=True, timeout=120).stdout.strip())
except Exception as _e:
    print("contents not updated (Word not available):", _e)

