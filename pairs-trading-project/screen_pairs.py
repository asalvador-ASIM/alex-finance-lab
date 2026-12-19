#!/usr/bin/env python3
"""
Cointegration screen — Project 2 extension 1 (README: "Screen honestly
for a cointegrated pair").

Candidate set pre-registered before seeing any result: 10 same-sector
large-cap pairs, all US-listed and liquid. Same method as
pairs_trading.py: Engle-Granger on the in-sample first 60% only,
5% critical value -3.34. Reports ALL pairs, pass and fail.
Backtests out-of-sample ONLY for pairs that pass — a pair that fails
the test is never traded, even in the backtest.

Data: Yahoo Finance chart API (free, no key), cached in data/ as
JSON (fetched 2026-12-02: 1,254 trading days, 2021-12-03 ->
2026-12-02). Runs read the cache by default, so results reproduce
offline; --refresh re-downloads and OVERWRITES the cache, which
changes every number downstream.

This is a learning / portfolio project. Not financial advice, not
a trading signal.

Usage:
    python3 screen_pairs.py              # cached data, offline
    python3 screen_pairs.py --refresh    # re-download (overwrites cache)
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

from pairs_trading import (EG_CRIT, IN_SAMPLE_FRAC, backtest,  # noqa: E402
                           engle_granger, fetch_prices, half_life)

# Pre-registered candidate set (chosen before any result was seen).
PAIRS = [
    ("XOM", "CVX"),   # integrated oil majors
    ("JPM", "BAC"),   # money-center banks
    ("V", "MA"),      # payments networks
    ("HD", "LOW"),    # home improvement
    ("WMT", "TGT"),   # big-box retail
    ("AAPL", "MSFT"),  # mega-cap tech
    ("LLY", "NVO"),   # pharma / GLP-1
    ("CAT", "DE"),    # heavy industrials
    ("GS", "MS"),     # investment banks
    ("JNJ", "PFE"),   # pharma majors
]


def screen_one(x_sym, y_sym, refresh=False):
    """Test one pair in-sample; backtest out-of-sample only if it passes.

    Returns True if the pair is cointegrated at 5%.
    """
    dx, px_all = fetch_prices(x_sym, refresh=refresh)
    dy, py_all = fetch_prices(y_sym, refresh=refresh)
    assert dx == dy, f"date mismatch {x_sym} {y_sym}"
    n = len(px_all)
    split = int(n * IN_SAMPLE_FRAC)
    eg = engle_granger(px_all[:split], py_all[:split])
    corr = float(np.corrcoef(px_all[:split], py_all[:split])[0, 1])
    hl = half_life(eg["spread"])
    print(f"{y_sym}/{x_sym}: n={n} {dx[0]}->{dx[-1]} corr={corr:.3f} "
          f"beta={eg['beta']:.4f} ADF={eg['adf_stat']:.2f} "
          f"(crit {EG_CRIT[0.05]:.2f}) pass={eg['cointegrated_5pct']} "
          f"half-life={f'{hl:.1f}d' if hl else 'n/a'}")
    if eg["cointegrated_5pct"]:
        trades, _eq, s = backtest(dx[split:], px_all[split:],
                                  py_all[split:], eg["beta"])
        print(f"  OOS BACKTEST: trades={s['n_trades']} "
              f"win={100 * s['win_rate']:.0f}% "
              f"P&L=${s['total_net']:,.2f} ({s['return_pct']:+.2f}%) "
              f"maxDD={s['max_drawdown_pct']:.2f}% "
              f"avgHold={s['avg_hold_days']:.1f}d")
        for t in trades:
            print(f"    {t['direction']:12s} {t['entry']} -> {t['exit']} "
                  f"net ${t['net']:+.2f}")
    return eg["cointegrated_5pct"]


def main(refresh=False):
    """Screen every pair; returns the number that errored."""
    passed = errors = 0
    for x_sym, y_sym in PAIRS:
        try:
            if screen_one(x_sym, y_sym, refresh=refresh):
                passed += 1
        except Exception as e:  # noqa: BLE001 - report the failure, keep going
            errors += 1
            print(f"{y_sym}/{x_sym}: FAILED: {e}")
    print(f"\n{passed}/{len(PAIRS)} pairs passed cointegration at 5%.")
    return errors


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh", action="store_true",
                    help="re-download prices (overwrites the cache)")
    sys.exit(1 if main(refresh=ap.parse_args().refresh) else 0)
