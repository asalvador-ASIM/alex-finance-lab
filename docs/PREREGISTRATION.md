# Pre-registration and kill criteria

**Status 2026-12-19: no forward test is registered.** Forward tests start
only when Alex registers them here, in his own words, before the window
opens. The earliest a 252-session window registered now could end is
December 2027.

## Why

Every out-of-sample window in this repo has already been looked at, some
of them more than once (the pairs window was re-run after a bug fix). A
window that has been seen is development data, however it was labeled at
the time. Only a window fixed in advance can support a performance claim.

## Standing kill criteria (apply to all projects now)

These rules already govern the code and docs:

1. A pair that fails Engle-Granger at 5% in-sample is never traded.
   (`pairs_trading.py` still prints the backtest for failed pairs, labeled
   "should not have been traded", to show the cost.)
2. A strategy that loses money out-of-sample after costs is killed and
   recorded. The entry/exit thresholds are not re-tuned until it passes.
3. A screen's passers are judged against the false-pass rate: at 5%,
   ~0.5 of 10 tests pass by chance. A single pass is a lead, not evidence.
4. A number is quoted only if the current code reproduces it from data in
   the repo. Superseded numbers are withdrawn, not edited.
5. Fixing a bug in a backtest turns its window into development data.

## Template for a forward test (blank until Alex fills it in)

Copy this block, fill every field before the start date, commit it, and
do not edit it afterwards except to append results.

```
ID:
Registered by / date (commit hash once pushed):
Hypothesis (one sentence, in Alex's words):
Instrument(s) and data source:
Window: start date, end date or session count
Exact rule (code path + commit hash, parameters frozen):
Costs and sizing assumptions:
Primary metric and the threshold that counts as success:
Kill criteria (what ends the test early or marks it failed):
What will be reported regardless of outcome:
```
