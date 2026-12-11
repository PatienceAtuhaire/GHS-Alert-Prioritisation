# Level 1: learn the five OOP ideas in 30 minutes

You do not need to understand the whole project yet. This folder is a **tiny, separate copy of the core idea**:
rank health alerts by how urgent they are, using different scoring methods. It uses plain Python only (no Streamlit, no database).

## How to use it

1. Install Python 3.11 or newer. For the tests only: `pip install pytest`.
2. Open a terminal **in this folder** (`learn/level1`).
3. Read the files **in this order**, running each one:

| Step | File | OOP idea | Run it |
|---|---|---|---|
| 1 | `alert.py` | **Encapsulation**: an object protects its own rules | `python alert.py` |
| 2 | `scorers.py` | **Abstraction**, **inheritance**, **composition** | read it, then run step 4 |
| 3 | `engine.py` | **Polymorphism**: one engine, many scorers | read it, then run step 4 |
| 4 | `demo.py` | all five working together | `python demo.py` |
| 5 | `test_level1.py` | how each promise is checked | `python -m pytest -q` |

4. Do the **exercises** in `EXERCISES.md`.
5. Only then move to the full project (see the map below).

## The five ideas in one sentence each

- **Encapsulation**: `Alert` refuses bad data and cannot be changed, so an invalid Alert can never exist.
- **Abstraction**: `ScoringStrategy` says *what* a scorer must do (`score`, `name`) without saying *how*.
- **Inheritance**: `SeverityScorer` and `CaseVolumeScorer` get that contract from `ScoringStrategy` and add only their own maths.
- **Composition**: `LatePenaltyScorer` *holds* another scorer and adds 5 points, instead of copying its code.
- **Polymorphism**: `Engine.rank()` just calls `score()`. It works with any scorer, and you can swap scorers while it runs.

## Where each idea lives in the full project

| Level 1 file | Full project file | What is extra there |
|---|---|---|
| `alert.py` | `ghs/domain/alert.py` | more fields, 1-to-5 ratings, 7-1-7 intervals |
| `scorers.py` | `ghs/scoring/base.py`, `ghs/scoring/strategies.py` | weights, explanations of every score |
| `engine.py` | `ghs/prioritisation/engine.py` | classification, 7-1-7 checks, audit log, pandas table |

Before opening the full project, read `SKIP_FOR_NOW.md` so you know what to ignore on a first pass.
