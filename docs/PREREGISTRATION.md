# Pre-registration and kill criteria

**Status 2026-12-19: no forward test is registered.** A forward test
starts only after I write it here, before the window opens. A 252-session
window registered now would end in December 2027 at the earliest.

## Why

Every out-of-sample window in this repo has already been looked at, and
the pairs window twice (before and after a bug fix). A window that has
been seen is development data, whatever it was called at the time. Only a
window fixed in advance can support a performance claim.

## Kill criteria (in force for every project)

1. A pair that fails Engle-Granger at 5% in-sample is never traded.
   `pairs_trading.py` still prints a backtest for failed pairs, labeled
   "should not have been traded", to show the cost.
2. A strategy that loses money out-of-sample after costs is killed and
   recorded. Entry and exit thresholds are not re-tuned until it passes.
3. A screen's passers are judged against the false-pass rate. At 5%,
   about 0.5 of 10 tests pass by chance, so a single pass is a lead, not
   evidence.
4. A number is quoted only if the current code reproduces it from data in
   the repo. Superseded numbers are withdrawn, not edited.
5. Fixing a bug in a backtest turns its window into development data.

## Forward-test template

Copy this block, fill in every field before the start date and commit it.
After that, only append results.

```
ID:
Registered (date, commit hash):
Hypothesis (one sentence):
Instrument(s) and data source:
Window (start date; end date or session count):
Exact rule (code path, commit hash, frozen parameters):
Costs and sizing:
Primary metric and success threshold:
Kill criteria (what ends the test early or marks it failed):
Reported regardless of outcome:
```
