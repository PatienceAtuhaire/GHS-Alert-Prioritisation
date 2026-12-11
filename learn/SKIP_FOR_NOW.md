# What to skip on your first pass of the full project

The full project does more than teach OOP. It is a working system. On a **first read**, ignore the parts below. They are good engineering, but you do not need them to understand the five ideas.

## Read first (about 6 files)
1. `ghs/domain/alert.py`: encapsulation
2. `ghs/scoring/base.py`: abstraction
3. `ghs/scoring/strategies.py`: inheritance and composition
4. `ghs/prioritisation/engine.py`: polymorphism
5. `tests/test_core.py`: how these promises are checked
6. `dashboard/views/command.py`: where the engine is used on screen

## Skip for now
| Skip | Why you can |
|---|---|
| `ghs/accounts/` (hashing, sign-in, lock-out) | security, not OOP basics |
| `ghs/cases/sqlite_store.py`, `store.py` | databases and storage |
| `ghs/cases/actions.py`, `service.py` | design patterns (Command, Facade): read after Level 1 |
| `ghs/domain/workflow.py` | a state machine |
| `dashboard/ui/` (icons, styles, colours) | visual design |
| `dashboard/views/login.py`, `setup.py`, `accounts.py` | screens for accounts |
| `tests/test_views.py`, `test_icons.py` | testing screens |
| `docs/`, `pitch/`, `tools/` | the report, decks, videos and the scripts that build them |

## When you are ready for more (in this order)
1. `ghs/cases/actions.py`: the Command pattern
2. `ghs/accounts/service.py`: why the first account is the administrator
3. `ghs/domain/workflow.py`: legal stage changes
4. `dashboard/app.py`: how the menu is built
