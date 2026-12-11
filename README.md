# Global Health Security: Alert Prioritisation Model

Object-oriented Python system that takes a health concern from a **community report** through **triage, verification, escalation and
response**, ranks every alert with an explainable score, and measures each event against the **7-1-7 target**
(detect <= 7 days, notify <= 1 day, respond <= 7 days).

## What is in this repository

Everything for the CSC8101 project is in this one folder.

| Deliverable | Open it |
|---|---|
| Source code | [`ghs/`](ghs) (the rules), [`dashboard/`](dashboard) (the screens), [`tests/`](tests) |
| Final report (12 pages) | [PDF](docs/GHS_Final_Report.pdf) / [Word](docs/GHS_Final_Report.docx) |
| Project proposal | [PDF](docs/GHS_Project_Proposal.pdf) / [Word](docs/GHS_Project_Proposal.docx) |
| Course presentation | [PDF](pitch/GHS_Course_Presentation.pdf) / [PowerPoint](pitch/GHS_Course_Presentation.pptx) |
| Business pitch deck | [PDF](pitch/GHS_Pitch_Deck.pdf) / [PowerPoint](pitch/GHS_Pitch_Deck.pptx) |
| Beginner path (Level 1) | [`learn/`](learn/README.md) |
| Demo and learning videos | too large for git; shared by link: _add links here_ |

Repository link, student name and registration number: _add here and on page 1 of the report_.

## New to OOP? Start with Level 1

Open **`learn/README.md`**: a 30-minute, plain-Python version of the five OOP ideas with exercises, then come back here.
The full project below is a working system and is larger; `learn/SKIP_FOR_NOW.md` says what to ignore on a first read.

## Start here (three minutes)

1. **What it is:** a system that takes a community health report through triage, verification and response, ranks every alert with an
   explainable score, and checks it against the 7-1-7 target.
2. **Where things are:** `ghs/` holds the rules (no screens), `dashboard/` holds the screens, `tests/` checks both,
   `docs/` is the written work, `pitch/` is the presentation material, `tools/` rebuilds the documents and videos.
3. **How a request flows:** screen (`dashboard/`) -> service (`ghs/cases`, `ghs/accounts`) -> scoring engine (`ghs/prioritisation`)
   -> domain and storage (`ghs/domain`, `ghs/repository`). Each layer only talks to the one below it.

## Run it

```
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Open the Home page, press **Add 5 sample reports** (synthetic, no personal data), then follow a report through the menu:
**Public > Report a concern**, **Response team > Call desk > District team > Laboratory > Regional centre**, then
**Management > Command centre** (switch the data source to *Live reports*).

## Quality checks

```
pip install -r requirements-dev.txt
pytest -q --cov=ghs        # 135 tests, 97% coverage of the ghs package
ruff check ghs dashboard tests
mypy
```

## Layout

```
ghs/                      the rules (no Streamlit here, so it can be tested and reused on its own)
  domain/                 Alert (immutable, validated), Stage + AlertWorkflow (state machine), Timeliness717
  scoring/                AlertScoringStrategy (ABC) <- WeightedRiskScorer | UrgencyScorer | Timeliness717Scorer
  prioritisation/         PrioritizationEngine, PriorityClassifier, AlertAnalytics
  repository/             AlertRepository (ABC) <- CsvAlertRepository
  governance/             AuditLog (append-only record of actions)
  accounts/               staff sign-in: PBKDF2 password hashes, SQLite user store, lock-out after 5 wrong attempts
  cases/                  AlertCase + CaseEvent, CaseAction commands, PermissionPolicy, PrivacyGuard,
                          CaseService (facade), CaseRepository (SQLite / JSON / in-memory), CaseAlertRepository (adapter)
dashboard/                the screens
  app.py                  grouped top navigation (Start, Public, My work, Account)
  views/                  home, guide, setup, login, accounts, community, workdesk (4 roles), command (ranking + 7-1-7)
  ui/                     design system: theme (colours), icons, styles (CSS), roles (wording),
                          widgets (badges, KPI cards, header), case_view (journey, stepper, timeline)
data/alerts.csv           12 synthetic alerts (demo data); the SQLite database data/ghs.db is created on first run
learn/                    Level 1: beginner path with 4 small files, tests and exercises
docs/                     the written work: final report, proposal, figures
pitch/                    course presentation, business pitch deck, demo video, student learning guide video
tools/                    scripts that rebuild the report, figures, decks, screenshots and video (not needed to run the app)
tests/                    test_core, test_cases, test_views (headless Streamlit), test_icons
```

## Sign-in and storage

Cases and staff accounts are kept in one SQLite file, `data/ghs.db` (older `data/cases.json` files are imported once).
Staff sign in; the public report and track pages need no account. Each person sees only their own work screen.

**The administrator is created first.** On the very first run the only screen is "First-time setup", which creates the
administrator account. Setup then closes for good. The administrator signs in, opens **Accounts** and creates every other
staff account (call desk, district, laboratory, regional centre, command centre, or more administrators). Nobody else can
create accounts.

By default the app runs in demonstration mode: the administrator gets an "Add sample accounts" button that creates one
account per role with a shared demo password (shown on the sign-in page). For real use set `GHS_DEMO_MODE=0`; accounts can
also be added with `python -m ghs.accounts.admin <username> "<Full name>" <admin|call_desk|district|lab|pheoc|analyst>`.
`GHS_DB` points the app at a different database file.

## Limits (be honest about them)

Data are synthetic. Scores support decision-making; they are not diagnoses or outbreak declarations.
Sign-in is real but basic (no password reset, no two-step verification, no HTTPS of its own). SQLite suits a pilot, not a
large multi-server deployment. Phone numbers and e-mail addresses are rejected so no contact data is stored.
