# GHS Alert Prioritisation Model (Global Health Security)

GHS Alert Prioritisation is an object-oriented Python system for public-health surveillance teams. It takes a health
concern from a **community report** through **call desk, district, laboratory and regional emergency centre** to a closed
response, ranks every alert with an **explainable score**, and measures each event against the **7-1-7 target**
(detect within 7 days, notify within 1 day, respond within 7 days).

Student project for CSC8101 Object-Oriented Programming, MSc Data Science and Analytics, Uganda Christian University.
Author: Atuhaire Patience (Access No. B41629, Reg. No. S26M19/059).

## What is included

- Community report form and tracking page (no account needed, no personal data stored)
- Staff roles: administrator, call desk, district, laboratory, regional centre and command centre
- Administrator-first sign-in with PBKDF2 password hashes and lock-out after repeated failures
- Three interchangeable scoring strategies, priority bands and a "Why this score?" explanation
- 7-1-7 timeliness scorecard, bottlenecks and district analytics
- Streamlit web interface for desktop and phone
- 135 automated tests (97% coverage), plus a beginner path in `learn/`

**New to the project, or running it on another laptop? Follow [`GETTING_STARTED.md`](GETTING_STARTED.md): install Python, download, start, first-use tour and troubleshooting.**

## Requirements on another PC

- Windows 10 or 11 (macOS and Linux also work with the PowerShell steps below)
- Python 3.10 or later, installed from [python.org](https://www.python.org/downloads/)
- Internet connection for the first `pip install`

No database file is needed. The app creates a fresh local SQLite database when it starts.

## Run it

1. Download or clone this repository.
2. Open the folder in File Explorer.
3. Double-click `run.bat`. The first time it creates a private Python environment and installs the requirements.
4. Open `http://localhost:8501` in a browser. Leave the launcher window open while using the app; press `Ctrl + C` there when finished.
5. On the first run the only screen is **First-time setup**: create the administrator, then add other accounts from **Accounts**.

If Windows asks which app should run the file, choose Python.

## Run it from PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run dashboard/app.py
```

The system starts **empty**: it runs on what the community reports, with no pre-loaded data. Open **Public > Report a concern**
and share a rumour (as a community member would), then follow it through the menu:
**Response team > Call desk > District team > Laboratory > Regional centre**, then
**Management > Command centre**, which ranks and explains the live reports.
To explore with sample reports and accounts instead, switch on **Demonstration mode** with the **Demo mode** switch at the top right of every page.
To start in demonstration mode set `GHS_DEMO_MODE=1`; to hide the toggle in a real deployment set `GHS_LOCK_MODE=1`.

## Run the tests

```powershell
pip install -r requirements-dev.txt
python -m pytest -q --cov=ghs
ruff check ghs dashboard tests learn
python -m mypy
```

## New to OOP? Start with Level 1

Open [`learn/README.md`](learn/README.md): a 30-minute, plain-Python version of the five OOP ideas with tests and exercises.
[`learn/SKIP_FOR_NOW.md`](learn/SKIP_FOR_NOW.md) says what to ignore on a first read of the full project.

## Project documents

Open [`docs/README.md`](docs/README.md) for the proposal, the 12-page report, the course presentation and the pitch deck.

## Project layout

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
docs/                     proposal, report and presentation (see docs/README.md)
tools/                    scripts that rebuild the report, figures, decks and videos (not needed to run the app)
tests/                    test_core, test_cases, test_views (headless Streamlit), test_icons
```

## Sign-in and storage

Cases and staff accounts are kept in one SQLite file, `data/ghs.db` (older `data/cases.json` files are imported once).
Staff sign in; the public report and track pages need no account. Each person sees only their own work screen.

**The administrator is created first.** On the very first run the only screen is "First-time setup", which creates the
administrator account. Setup then closes for good. The administrator signs in, opens **Accounts** and creates every other
staff account (call desk, district, laboratory, regional centre, command centre, or more administrators). Nobody else can
create accounts.

By default the app runs in **open mode**: no sample data, no sample accounts. The top-right switch (or `GHS_DEMO_MODE=1`) switches to demonstration mode, where the
administrator gets an "Add sample accounts" button (one account per role, shared demo password shown on the sign-in page) and the
Home and work desks offer "Add 5 sample reports". Accounts can also be added with
`python -m ghs.accounts.admin <username> "<Full name>" <admin|call_desk|district|lab|pheoc|analyst>`.
`GHS_DB` points the app at a different database file.

## Limits

Data are synthetic. Scores support decision-making; they are not diagnoses or outbreak declarations.
Sign-in is real but basic (no password reset, no two-step verification, no HTTPS of its own). SQLite suits a pilot, not a
large multi-server deployment. Phone numbers and e-mail addresses are rejected so no contact data is stored.

## Important note

This is a demonstration system running on synthetic data. Scores support decision-making; they are not diagnoses or outbreak
declarations. Before real use, keep open mode (the default), set `GHS_LOCK_MODE=1` to hide the toggle, choose strong administrator credentials and review the limits above.
