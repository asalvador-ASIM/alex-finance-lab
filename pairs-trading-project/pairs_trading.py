#!/usr/bin/env python3
"""
Pairs Trading — Project 2 (starter)

Source: Mariana Antaya (@mar_antaya), "Financial Engineering / Projects
I wish I did sooner," Part 1 — project 2 of 2. Project 1 (options
pricer) is in ../options-pricer-project/.

Goal (Alex's words, 2026-12-01): build projects that would look good
to an employer or to Eller College for getting into finance.

What this does
--------------
1. Loads real daily closes for two stocks (default KO / PEP, the
   reel's example; NVDA / AMD with --pair NVDA AMD).
2. Tests whether the pair is cointegrated — Engle-Granger two-step:
   OLS y = a + b*x, then an Augmented Dickey-Fuller test on the
   residuals. Cointegration is NOT correlation: two stocks can be
   0.95 correlated and still drift apart forever. A cointegrated
   pair has a spread that mean-reverts.
3. Backtests a z-score spread rule OUT OF SAMPLE: the hedge ratio
   is fitted on the first 60% of the data, then traded on the
   last 40% it never saw. Signals are computed at the close and
   executed at the NEXT close — no lookahead.
4. Sizes each trade as one unit of the tested spread: shares_y for
   $10,000 of y, hedged with beta x shares_y of x.
5. Includes transaction costs (5 bps of traded notional per leg per
   trade) and reports trades, win rate, total P&L, max drawdown. If
   it fails out-of-sample, the result is the result: record the
   kill, don't tune the thresholds until it passes.

Data: Yahoo Finance chart API (free, no key), cached in data/ as
JSON so runs are reproducible offline. --refresh re-downloads and
OVERWRITES the cache. Set LAB_OFFLINE=1 to forbid any download.
KO/PEP/NVDA/AMD: 2021-12-02 to 2026-12-01 (fetched 2026-12-01);
the other 20 tickers: 2021-12-03 to 2026-12-02 (fetched 2026-12-02);
1,254 trading days each.

This is a learning / portfolio project. Not financial advice, not
a trading signal.

Usage:
    python3 pairs_trading.py                 # KO / PEP
    python3 pairs_trading.py --pair NVDA AMD
    python3 pairs_trading.py --test          # self-tests (synthetic data)
    python3 pairs_trading.py --refresh       # re-download prices
"""

import argparse
import json
import math
import os
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}

# Engle-Granger cointegration critical values for the ADF test on
# residuals, 2 series, constant, no trend (MacKinnon 2010, as used
# by statsmodels' coint). The residual test is stricter than a plain
# ADF because the hedge ratio was fitted to the same data.
EG_CRIT = {0.01: -3.90, 0.05: -3.34, 0.10: -3.05}
# Plain ADF critical values, constant, no trend, large sample.
ADF_CRIT = {0.01: -3.43, 0.05: -2.86, 0.10: -2.57}

COST_BPS_PER_LEG = 5.0      # per trade (entry or exit), per leg
CAPITAL_PER_SIDE = 10_000.0  # dollars per leg when a trade is on
IN_SAMPLE_FRAC = 0.60
Z_WINDOW = 60                # rolling window for the spread z-score
Z_ENTRY = 2.0
Z_EXIT = 0.5


# ---------------------------------------------------------------- data

def fetch_prices(symbol, refresh=False):
    """Daily closes from Yahoo Finance chart API; cached in data/.

    Returns (dates, prices) with missing closes dropped. With
    LAB_OFFLINE=1 a missing cache file raises instead of downloading.
    """
    path = os.path.join(DATA_DIR, f"{symbol}.json")
    if not refresh and os.path.exists(path):
        with open(path) as f:
            raw = json.load(f)
    elif os.environ.get("LAB_OFFLINE") == "1":
        raise RuntimeError(f"LAB_OFFLINE=1 but {path} needs a download")
    else:
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
               f"{symbol}?range=5y&interval=1d")
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = json.load(resp)
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(path, "w") as f:
            json.dump(raw, f)
    r = raw["chart"]["result"][0]
    ts = r["timestamp"]
    closes = r["indicators"]["quote"][0]["close"]
    tz = ZoneInfo("America/New_York")
    dates = [datetime.fromtimestamp(t, tz).date().isoformat() for t in ts]
    prices = np.array([c for c in closes if c is not None], dtype=float)
    dates = [d for d, c in zip(dates, closes) if c is not None]
    return dates, prices


# ---------------------------------------------------------------- stats

def ols(y, X):
    """OLS with intercept handling left to the caller. Returns beta,
    residuals, and the standard error of each coefficient."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    dof = max(n - k, 1)
    s2 = float(resid @ resid) / dof
    try:
        cov = s2 * np.linalg.inv(X.T @ X)
        se = np.sqrt(np.maximum(np.diag(cov), 0.0))
    except np.linalg.LinAlgError:
        se = np.full(k, np.nan)
    return beta, resid, se


def adf_stat(series, max_lag=10):
    """Augmented Dickey-Fuller test statistic on a 1-D series.

    Regression: dY_t = a + g*Y_{t-1} + sum_i d_i*dY_{t-i}.
    Lag length chosen by BIC. Returns (statistic, lags_used).
    The statistic is g / SE(g); more negative = more stationary.
    """
    y = np.asarray(series, dtype=float)
    dy = np.diff(y)
    n = len(dy)
    best = None
    for p in range(0, max_lag + 1):
        if n - p - 1 < 20:
            break
        y_lag = y[p:n]                  # Y_{t-1}
        target = dy[p:]                 # dY_t
        cols = [np.ones(len(target)), y_lag]
        for i in range(1, p + 1):
            cols.append(dy[p - i:n - i])
        X = np.column_stack(cols)
        beta, resid, se = ols(target, X)
        k = X.shape[1]
        rss = float(resid @ resid)
        bic = n * math.log(max(rss, 1e-300) / n) + k * math.log(n)
        if best is None or bic < best[0]:
            best = (bic, beta[1] / se[1] if se[1] > 0 else np.nan, p)
    return best[1], best[2]


def engle_granger(x, y):
    """Engle-Granger two-step cointegration test.

    Returns dict with hedge ratio beta, intercept, spread (residuals),
    ADF statistic on the spread, lags used, and whether it rejects
    the 'no cointegration' null at 5%.
    """
    X = np.column_stack([np.ones(len(x)), x])
    beta, resid, _ = ols(y, X)
    stat, lags = adf_stat(resid)
    return {
        "alpha": float(beta[0]),
        "beta": float(beta[1]),
        "spread": resid,
        "adf_stat": float(stat),
        "lags": lags,
        "cointegrated_5pct": bool(stat < EG_CRIT[0.05]),
    }


def half_life(spread):
    """Mean-reversion half-life in days from an AR(1) fit on the
    spread. None if the AR(1) coefficient is not in (0, 1)."""
    u = np.asarray(spread, dtype=float)
    X = np.column_stack([np.ones(len(u) - 1), u[:-1]])
    beta, _, _ = ols(u[1:], X)
    phi = beta[1]
    if 0 < phi < 1:
        return float(-math.log(2) / math.log(phi))
    return None


# ---------------------------------------------------------------- backtest

def hedge_shares(beta, shares_y):
    """Shares of x per position: beta x shares_y.

    beta comes from regressing price y on price x in levels, so it is
    a share ratio. Scaling it by capital / px instead would put on a
    position that is not the spread the cointegration test approved.
    """
    return beta * shares_y


def backtest(dates, px, py, beta, capital=CAPITAL_PER_SIDE,
             cost_bps=COST_BPS_PER_LEG):
    """Z-score spread rule, out-of-sample by construction: the caller
    passes only the out-of-sample slice; beta was fitted earlier.

    Signal at close t (rolling 60-day z of the spread), executed at
    close t+1. Long the spread = long shares_y of y, short
    beta * shares_y of x; short the spread = the reverse. shares_y is
    set so the y leg is $capital at entry, and the x leg is sized in
    shares from the hedge ratio, so the position holds exactly one
    unit of the traded spread (py - beta*px) per y share and its P&L
    is shares_y * change in spread. The x leg's dollar size is
    therefore beta * shares_y * px, not $capital.
    Costs are cost_bps of each leg's actual traded notional.
    Any open position is force-closed at the last close and logged.
    Returns (trades, equity_curve, summary).
    """
    spread = py - beta * px
    n = len(spread)
    cash = 2 * capital
    pos = 0                 # +1 long spread, -1 short spread, 0 flat
    shares_y = shares_x = 0.0
    entry_idx = None
    entry_py = entry_px = 0.0
    entry_cost = 0.0
    trades = []
    equity = []

    def trade_cost(i):
        notional = shares_y * py[i] + abs(shares_x) * px[i]
        return notional * cost_bps / 10_000

    def open_trade(i, direction):
        nonlocal cash, pos, shares_y, shares_x
        nonlocal entry_idx, entry_py, entry_px, entry_cost
        shares_y = capital / py[i]
        shares_x = hedge_shares(beta, shares_y)
        entry_cost = trade_cost(i)
        cash -= entry_cost
        pos, entry_idx = direction, i
        entry_py, entry_px = py[i], px[i]

    def close_trade(i, forced=False):
        nonlocal cash, pos, shares_y, shares_x
        pnl_y = shares_y * (py[i] - entry_py)
        pnl_x = -shares_x * (px[i] - entry_px)
        if pos < 0:  # short spread: signs flip
            pnl_y, pnl_x = -pnl_y, -pnl_x
        exit_cost = trade_cost(i)
        gross = pnl_y + pnl_x
        cash += gross - exit_cost  # realise the trade P&L into cash
        trades.append({
            "direction": "long spread" if pos > 0 else "short spread",
            "entry": dates[entry_idx], "exit": dates[i],
            "hold_days": i - entry_idx,
            "gross": gross, "cost": entry_cost + exit_cost,
            "net": gross - entry_cost - exit_cost, "forced": forced,
        })
        pos, shares_y, shares_x = 0, 0.0, 0.0

    pending = None  # ('open', dir) or ('close',) to execute at next close
    for t in range(Z_WINDOW, n):
        # 1. Execute yesterday's signal at today's close.
        if pending is not None:
            if pending[0] == "open":
                open_trade(t, pending[1])
            else:
                close_trade(t)
            pending = None
        # 2. Compute today's signal; it executes at the NEXT close.
        if t < n - 1:
            window = spread[t - Z_WINDOW + 1:t + 1]
            mu, sd = float(np.mean(window)), float(np.std(window, ddof=1))
            z = 0.0 if sd == 0 else (spread[t] - mu) / sd
            if pos == 0 and abs(z) > Z_ENTRY and t < n - 2:
                pending = ("open", 1 if z < 0 else -1)
            elif pos != 0 and abs(z) < Z_EXIT:
                pending = ("close",)
        # 3. Mark to market at today's close (positions as of now).
        mtm = 0.0
        if pos != 0:
            mtm = shares_y * (py[t] - entry_py) - shares_x * (px[t] - entry_px)
            if pos < 0:
                mtm = -mtm
        equity.append(cash + mtm)

    if pos != 0:
        close_trade(n - 1, forced=True)
    equity.append(cash)

    eq = np.array(equity)
    peak = np.maximum.accumulate(eq)
    dd = np.where(peak > 0, (eq - peak) / peak, 0.0)
    wins = [t for t in trades if t["net"] > 0]
    total_net = sum(t["net"] for t in trades)
    summary = {
        "n_trades": len(trades),
        "win_rate": len(wins) / len(trades) if trades else 0.0,
        "total_net": total_net,
        "return_pct": 100 * total_net / (2 * capital),
        "max_drawdown_pct": 100 * float(np.min(dd)),
        "avg_hold_days": float(np.mean([t["hold_days"] for t in trades])) if trades else 0.0,
    }
    return trades, eq, summary


# ---------------------------------------------------------------- main

def run(sym_x, sym_y, refresh=False):
    dates_x, px_all = fetch_prices(sym_x, refresh)
    dates_y, py_all = fetch_prices(sym_y, refresh)
    assert dates_x == dates_y, "date mismatch between the two series"
    dates, px, py = dates_x, px_all, py_all
    n = len(px)
    split = int(n * IN_SAMPLE_FRAC)
    print(f"{sym_y} / {sym_x}: {n} trading days, "
          f"{dates[0]} -> {dates[-1]}")
    print(f"In-sample (fit): {dates[0]} -> {dates[split - 1]} "
          f"({split} days)")
    print(f"Out-of-sample (trade): {dates[split]} -> {dates[-1]} "
          f"({n - split} days)\n")

    # 1. Cointegration on the in-sample slice only.
    eg = engle_granger(px[:split], py[:split])
    corr = float(np.corrcoef(px[:split], py[:split])[0, 1])
    hl = half_life(eg["spread"])
    print("ENGLE-GRANGER (in-sample)")
    print(f"  correlation (levels): {corr:.3f}  <- not the test")
    print(f"  hedge ratio beta:     {eg['beta']:.4f} "
          f"(y = {eg['alpha']:.2f} + {eg['beta']:.4f} * x)")
    print(f"  ADF on spread:        {eg['adf_stat']:.2f} "
          f"(lags {eg['lags']}; 5% crit {EG_CRIT[0.05]:.2f})")
    print(f"  cointegrated at 5%:   {eg['cointegrated_5pct']}")
    print(f"  spread half-life:     "
          f"{f'{hl:.1f} days' if hl else 'not mean-reverting'}\n")

    # 2. Trade the out-of-sample slice with that beta.
    if not eg["cointegrated_5pct"]:
        print("NOTE: this pair FAILED the cointegration test above, so "
              "the rule below should not have been traded at all. It is\n"
              "run anyway, on the out-of-sample slice only, to show what\n"
              "happens when you trade a spread that does not mean-revert.\n")
    trades, eq, s = backtest(dates[split:], px[split:], py[split:],
                             eg["beta"])
    print("BACKTEST (out-of-sample, costs included)")
    print(f"  rule: enter |z| > {Z_ENTRY} (60-day window), "
          f"exit |z| < {Z_EXIT}, next-close execution")
    print(f"  sizing: ${CAPITAL_PER_SIDE:,.0f} of {sym_y} per trade, "
          f"hedged with beta x shares_y of {sym_x}")
    print(f"  cost: {COST_BPS_PER_LEG} bps of traded notional per leg "
          f"per trade")
    print(f"  trades: {s['n_trades']}, win rate: "
          f"{100 * s['win_rate']:.0f}%")
    print(f"  total P&L: ${s['total_net']:,.2f} "
          f"({s['return_pct']:+.2f}% of a ${2 * CAPITAL_PER_SIDE:,.0f} "
          f"starting account)")
    print(f"  max drawdown: {s['max_drawdown_pct']:.2f}%")
    print(f"  avg hold: {s['avg_hold_days']:.1f} days")
    for t in trades:
        flag = " (forced close)" if t["forced"] else ""
        print(f"    {t['direction']:12s} {t['entry']} -> {t['exit']} "
              f"({t['hold_days']:3d}d) net ${t['net']:+8.2f}{flag}")
    print()
    if s["n_trades"] == 0:
        print("VERDICT: no trades fired out-of-sample — the spread never "
              "reached |z| > 2. That is a result, not a bug.")
    elif s["total_net"] <= 0:
        print("VERDICT: FAILED out-of-sample. Do not tune the thresholds "
              "until it passes — record the kill and move on.")
    else:
        print("VERDICT: profitable out-of-sample, but check it before "
              "believing it: is the win rate from a few trades? Would "
              "it survive wider costs? One pair, one window.")
    return eg, s


# ---------------------------------------------------------------- self-tests

def _synth_cointegrated(seed=7, n=500, beta=2.0):
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    u = np.zeros(n)
    for t in range(1, n):
        u[t] = 0.5 * u[t - 1] + rng.normal(0, 1)
    return x, beta * x + u


def test_eg_recovers_beta_and_rejects():
    x, y = _synth_cointegrated()
    eg = engle_granger(x, y)
    assert abs(eg["beta"] - 2.0) < 0.15, f"beta {eg['beta']}"
    assert eg["cointegrated_5pct"], f"ADF {eg['adf_stat']}"
    print("  ok: synthetic cointegrated pair -> beta recovered, "
          f"ADF {eg['adf_stat']:.2f} rejects")


def test_eg_independent_walks_do_not_reject():
    rng = np.random.default_rng(11)
    x = np.cumsum(rng.normal(0, 1, 500))
    y = np.cumsum(rng.normal(0, 1, 500))
    eg = engle_granger(x, y)
    assert not eg["cointegrated_5pct"], f"ADF {eg['adf_stat']}"
    print("  ok: independent random walks -> no cointegration "
          f"(ADF {eg['adf_stat']:.2f})")


def test_adf_stationary_vs_walk():
    rng = np.random.default_rng(3)
    ar = np.zeros(500)
    for t in range(1, 500):
        ar[t] = 0.5 * ar[t - 1] + rng.normal(0, 1)
    stat, _ = adf_stat(ar)
    assert stat < ADF_CRIT[0.05], f"AR(1) ADF {stat}"
    walk = np.cumsum(rng.normal(0, 1, 500))
    stat2, _ = adf_stat(walk)
    assert stat2 > ADF_CRIT[0.05], f"walk ADF {stat2}"
    print(f"  ok: ADF rejects stationary AR(1) ({stat:.2f}) and not "
          f"a random walk ({stat2:.2f})")


def test_backtest_accounting():
    rng = np.random.default_rng(5)
    n = 400
    x = 50 + np.cumsum(rng.normal(0, 0.5, n))
    y = 100 + 2.0 * (x - 50) + rng.normal(0, 1.0, n)
    dates = [f"day-{i}" for i in range(n)]
    trades, eq, s = backtest(dates, x, y, 2.0)
    total = sum(t["net"] for t in trades)
    assert abs((eq[-1] - eq[0]) - total) < 1e-6, "equity != sum of trades"
    assert s["max_drawdown_pct"] <= 0.0
    assert all(t["hold_days"] > 0 for t in trades)
    print(f"  ok: accounting consistent over {len(trades)} synthetic "
          f"trades; equity change == sum of trade P&L")


def test_hedge_sizing_trades_the_spread():
    """Each trade's gross P&L must equal shares_y * change in spread."""
    rng = np.random.default_rng(5)
    n = 400
    x = 50 + np.cumsum(rng.normal(0, 0.5, n))
    y = 100 + 2.0 * (x - 50) + rng.normal(0, 1.0, n)
    beta, capital = 2.0, CAPITAL_PER_SIDE
    dates = [f"day-{i}" for i in range(n)]
    oos = slice(100, n)
    trades, _eq, _s = backtest(dates[oos], x[oos], y[oos], beta)
    assert trades, "expected synthetic trades"
    assert hedge_shares(beta, 30.0) == 60.0
    spread = y - beta * x
    for t in trades:
        i, j = int(t["entry"][4:]), int(t["exit"][4:])
        sign = 1.0 if t["direction"] == "long spread" else -1.0
        expected = sign * (capital / y[i]) * (spread[j] - spread[i])
        assert abs(t["gross"] - expected) < 1e-6, (t, expected)
        old_x = beta * capital / x[i]
        assert abs(old_x - hedge_shares(beta, capital / y[i])) > 1.0
    print(f"  ok: hedge = beta x shares_y; gross P&L == shares_y x "
          f"change in spread on all {len(trades)} synthetic trades")


def run_tests():
    print("Self-tests (synthetic data with known ground truth):")
    test_eg_recovers_beta_and_rejects()
    test_eg_independent_walks_do_not_reject()
    test_adf_stationary_vs_walk()
    test_backtest_accounting()
    test_hedge_sizing_trades_the_spread()
    print("All 5 self-tests passed.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, default=["KO", "PEP"],
                    metavar=("X", "Y"))
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()
    if args.test:
        run_tests()
    else:
        run(args.pair[0], args.pair[1], args.refresh)
