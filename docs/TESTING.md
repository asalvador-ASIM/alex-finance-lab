# Testing

## How to run

```bash
pip install -r requirements.txt
python3 run_all.py --tests   # 20 self-tests only
python3 run_all.py           # self-tests + all analyses + charts (offline)
```

Each script also runs alone with `--test`. Every self-test uses synthetic
data with a known answer, so no network or cached data is needed for them.

## Verified 2026-12-19 (fresh clone, offline)

Environment: Linux, numpy 2.0.2, scipy 1.13.1, matplotlib 3.9.4, run on
both Python 3.9.25 and Python 3.12.3 with the network disabled
(`LAB_OFFLINE=1`). The cached `data/*.json` files were byte-identical
before and after the run.

| Script | Result |
|---|---|
| `options-pricer-project/options_pricer.py --test` | All 6 self-tests passed |
| `pairs-trading-project/pairs_trading.py --test` | All 5 self-tests passed (new: hedge sizing trades the spread) |
| `markowitz-project/markowitz.py --test` | All 6 self-tests pass |
| `quality-screener/screener.py --test` | All 3 self-tests passed |
| `python3 run_all.py` | 11/11 steps passed |

Total: 20/20 self-tests. Before the hedge-sizing fix the same fresh clone
(commit 0e8637b) passed 19/19 (pairs had 4 tests). The new pairs test
fails if the old `beta × capital / price_x` sizing is restored.

Charts are byte-identical across reruns of `scripts/make_charts.py` on
the same machine (here, on both Python versions). On other hardware the
efficient-frontier PNG can differ in its bytes because SLSQP output varies
in the last floating-point bits; the plotted results do not change.
CI (`.github/workflows/tests.yml`, shown as the "tests: 20/20" badge) runs
`python run_all.py` on Python 3.9 and 3.12 and checks that the cached price
data is unchanged. `run_all.py` exits non-zero unless exactly 20 self-tests
pass (`EXPECTED_SELF_TESTS`), so the badge count is enforced by CI rather
than written by hand.
