# Level 1 exercises

Work in `learn/level1`. After each change, run `python demo.py` and `python -m pytest -q`.
Stuck? Hints are at the end. Try first.

## 1. Read and predict (no coding)
Open `demo.py`. Before running it, write down which district you expect to rank first under each strategy. Run it. Were you right? Why did the order change?

## 2. Add a field (encapsulation)
Add `reported_by: str = "community"` to `Alert`. Make `__post_init__` refuse a blank value. Add a test that a blank `reported_by` raises `ValueError`.

## 3. Add a scorer (abstraction + inheritance)
In `scorers.py`, write `SpeedScorer(ScoringStrategy)`: score is 100 when `notification_hours` is 0 and drops by 2 points per hour, never below 0.
Run it with `engine.set_strategy(SpeedScorer())` in `demo.py`. Add a test that the score is always between 0 and 100.

## 4. Combine scorers (composition)
Write `AveragePairScorer(a, b)` that holds two scorers and returns the average of their scores. Try `AveragePairScorer(SeverityScorer(), CaseVolumeScorer())`. Which alert wins now?

## 5. Break it on purpose (understand the guards)
- Try `ScoringStrategy()`. What error appears, and which line of code causes it?
- Try `Engine(SeverityScorer()).set_strategy("hello")`. Find the line that raised the error.
- Remove `frozen=True` from `Alert` and run the tests. Which test fails, and why does that matter?

## 6. Bridge to the full project
Find, in `ghs/scoring/strategies.py`, the real `Timeliness717Scorer`. Compare it with your `LatePenaltyScorer`. What is the same? What is extra?

---

## Hints
- Exercise 2: copy the pattern used for `alert_id`.
- Exercise 3: `max(0.0, 100 - 2 * alert.notification_hours)`.
- Exercise 4: store both scorers in `__init__`, then `(self._a.score(x) + self._b.score(x)) / 2`.
- Exercise 5: a `TypeError` about abstract methods; the guard is the `@abstractmethod` markers on the base class.
