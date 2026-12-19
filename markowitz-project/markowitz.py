#!/usr/bin/env python3
"""
Markowitz Portfolio Optimization — Project 3 (starter)

Source: Nishant Gaire (@nishantaqc) reel shared 2026-12-04, project 1
of 3. Projects 1-2 (options pricer, pairs trading) are in
../options-pricer-project/ and ../pairs-trading-project/.

Goal (Alex's words, 2026-12-01): build projects that would look good
to an employer or to Eller College for getting into finance.

What this does
--------------
1. Loads real daily closes for 8 diversified large caps (one per
   sector, chosen before seeing any result): AAPL, JPM, XOM, JNJ,
   WMT, CAT, HD, LLY.
2. Estimates expected returns (mu) and the covariance matrix on the
   IN-SAMPLE first 60% only, annualised (252 trading days).
3. Solves three long-only, fully-invested portfolios on those
   estimates: minimum-volatility, maximum-Sharpe, and an
   equal-weight benchmark that uses no estimates at all.
4. Holds those weights constant OUT OF SAMPLE on the last 40% the
   estimates never saw (rebalanced back to target every day, no
   costs), and reports annualised return, volatility, Sharpe, and
   max drawdown for each.
5. Stress-tests the inputs, because that is the honest core of
   Markowitz: mu estimated from history is extremely noisy, so the
   "optimal" weights swing hard when mu moves a little. Two checks:
   (a) re-optimise max-Sharpe with every mu shifted by +/-2%/yr in
       the direction that hurts each holding most/least, and
   (b) re-optimise on each half of the in-sample window separately
       and compare the weights.
   A shrinkage-covariance variant (covariance shrunk 20% toward its
   diagonal) is included for the min-vol portfolio.

The lesson to defend in an interview: the optimizer is exact, the
inputs are not. Min-vol (which ignores mu) is far more stable than
max-Sharpe (which leans on the noisiest input). Equal weight is a
serious benchmark, not a straw man.

Data: Yahoo Finance chart API closes cached in data/ (copied from
the pairs project cache, fetched 2026-12-01/02; split-adjusted, not
dividend-adjusted). --refresh re-downloads and overwrites the cache;
LAB_OFFLINE=1 forbids any download.

This is a learning / portfolio project. Not financial advice, not a
recommendation to hold these weights.

Usage:
    python3 markowitz.py            # full run on cached data
    python3 markowitz.py --test     # self-tests (synthetic data)
    python3 markowitz.py --refresh  # re-download prices first
"""

import argparse
import json
import os
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
from scipy.optimize import minimize

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}

TICKERS = ["AAPL", "JPM", "XOM", "JNJ", "WMT", "CAT", "HD", "LLY"]
IN_SAMPLE_FRAC = 0.60
TRADING_DAYS = 252
RISK_FREE = 0.04          # assumption, stated — Sharpe depends on it
SHRINKAGE = 0.20          # covariance shrinkage toward diagonal
MU_SHIFT = 0.02           # +/-2%/yr stress on expected returns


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


def load_returns(refresh=False):
    """Aligned daily simple returns, shape (days, assets)."""
    all_dates, cols = None, []
    for sym in TICKERS:
        dates, prices = fetch_prices(sym, refresh=refresh)
        if all_dates is None:
            all_dates = dates
        assert dates == all_dates, f"date mismatch {sym}"
        cols.append(prices)
    px = np.column_stack(cols)
    rets = px[1:] / px[:-1] - 1.0
    return all_dates[1:], rets


# ------------------------------------------------------------ optimizer

def annualise(rets):
    mu = rets.mean(axis=0) * TRADING_DAYS
    cov = np.cov(rets, rowvar=False) * TRADING_DAYS
    return mu, cov


def shrink_cov(cov, delta=SHRINKAGE):
    return (1 - delta) * cov + delta * np.diag(np.diag(cov))


def _solve(objective, n):
    cons = {"type": "eq", "fun": lambda w: w.sum() - 1.0}
    res = minimize(objective, np.full(n, 1.0 / n), method="SLSQP",
                   bounds=[(0.0, 1.0)] * n, constraints=cons,
                   options={"maxiter": 1000, "ftol": 1e-12})
    if not res.success:
        raise RuntimeError(f"optimizer failed: {res.message}")
    w = np.clip(res.x, 0.0, None)
    return w / w.sum()


def min_vol_weights(cov):
    return _solve(lambda w: float(w @ cov @ w), cov.shape[0])


def max_sharpe_weights(mu, cov, rf=RISK_FREE):
    def neg_sharpe(w):
        vol = np.sqrt(float(w @ cov @ w))
        return -float(w @ mu - rf) / vol if vol > 0 else 0.0
    return _solve(neg_sharpe, len(mu))


def portfolio_stats(weights, rets, rf=RISK_FREE):
    """Annualised stats for constant weights on a returns matrix.

    rets @ weights applies the same weights every day, i.e. the
    portfolio is rebalanced to target daily at zero cost. A
    buy-and-hold (drifting-weight) portfolio would differ.
    """
    port = rets @ weights
    ann_ret = float(port.mean() * TRADING_DAYS)
    ann_vol = float(port.std(ddof=1) * np.sqrt(TRADING_DAYS))
    sharpe = (ann_ret - rf) / ann_vol if ann_vol > 0 else float("nan")
    equity = np.cumprod(1.0 + port)
    peak = np.maximum.accumulate(equity)
    max_dd = float(np.min(equity / peak - 1.0))
    total = float(equity[-1] - 1.0)
    return {"ann_return": ann_ret, "ann_vol": ann_vol,
            "sharpe": sharpe, "max_drawdown": max_dd, "total": total}


def fmt_weights(w):
    return "  ".join(f"{s} {100 * x:5.1f}%" for s, x in zip(TICKERS, w))


def fmt_stats(label, s):
    return (f"{label:28s} return {100 * s['ann_return']:6.2f}%/yr  "
            f"vol {100 * s['ann_vol']:5.2f}%  Sharpe {s['sharpe']:5.2f}  "
            f"maxDD {100 * s['max_drawdown']:6.2f}%  "
            f"total {100 * s['total']:+.1f}%")


# ----------------------------------------------------------------- main

def run(refresh=False):
    dates, rets = load_returns(refresh=refresh)
    n = len(rets)
    split = int(n * IN_SAMPLE_FRAC)
    in_rets, out_rets = rets[:split], rets[split:]
    mu, cov = annualise(in_rets)

    print(f"Universe: {', '.join(TICKERS)} (one per sector, pre-chosen)")
    print(f"Data: {dates[0]} -> {dates[-1]}, {n} return days; "
          f"in-sample {dates[0]}->{dates[split - 1]} ({split}d), "
          f"out-of-sample {dates[split]}->{dates[-1]} ({n - split}d)")
    print(f"Assumptions: long-only, fully invested, constant weights "
          f"(daily rebalanced) OOS, "
          f"risk-free {100 * RISK_FREE:.0f}%, no costs/taxes, "
          f"split-adjusted closes (not dividend-adjusted)\n")

    print("In-sample estimates (annualised):")
    for s, m, v in zip(TICKERS, mu, np.sqrt(np.diag(cov))):
        print(f"  {s:5s} mu {100 * m:6.2f}%/yr   vol {100 * v:5.2f}%")
    # Standard error of mu: the number that should scare you.
    se_mu = np.sqrt(np.diag(cov)) / np.sqrt(split / TRADING_DAYS)
    print(f"  Standard error of each mu estimate: roughly "
          f"{100 * se_mu.min():.0f}-{100 * se_mu.max():.0f}%/yr. "
          f"The inputs are guesses with error bars wider than most "
          f"of the differences between them.\n")

    w_minvol = min_vol_weights(cov)
    w_minvol_shrunk = min_vol_weights(shrink_cov(cov))
    w_sharpe = max_sharpe_weights(mu, cov)
    w_equal = np.full(len(TICKERS), 1.0 / len(TICKERS))
    portfolios = [("Minimum volatility", w_minvol),
                  ("Min-vol, shrunk cov", w_minvol_shrunk),
                  ("Maximum Sharpe", w_sharpe),
                  ("Equal weight (benchmark)", w_equal)]

    print("Weights from in-sample estimates:")
    for label, w in portfolios:
        print(f"  {label:28s} {fmt_weights(w)}")
    print("\nIn-sample performance (flattering — the optimizer saw this):")
    for label, w in portfolios:
        print("  " + fmt_stats(label, portfolio_stats(w, in_rets)))
    print("\nOut-of-sample performance (constant weights, daily "
          "rebalanced, no costs, unseen data):")
    for label, w in portfolios:
        print("  " + fmt_stats(label, portfolio_stats(w, out_rets)))

    print("\nSensitivity 1 — shift mu 2%/yr against/for the "
          "max-Sharpe picks\n(picks -2% and rejects +2%, then the reverse):")
    direction = np.where(w_sharpe > 0.01, 1.0, -1.0)
    w_down = max_sharpe_weights(mu - MU_SHIFT * direction, cov)
    w_up = max_sharpe_weights(mu + MU_SHIFT * direction, cov)
    print(f"  against picks:   {fmt_weights(w_down)}")
    print(f"  mu as estimated: {fmt_weights(w_sharpe)}")
    print(f"  for picks:       {fmt_weights(w_up)}")
    print(f"  Largest single weight swing from a 2% input change: "
          f"{100 * max(np.max(np.abs(w_down - w_sharpe)), np.max(np.abs(w_up - w_sharpe))):.1f} "
          f"percentage points.")

    print("\nSensitivity 2 — re-estimate on each half of in-sample:")
    half = split // 2
    mu1, cov1 = annualise(in_rets[:half])
    mu2, cov2 = annualise(in_rets[half:])
    for label, fn in [("min-vol", lambda m, c: min_vol_weights(c)),
                      ("max-Sharpe", max_sharpe_weights)]:
        wa, wb = fn(mu1, cov1), fn(mu2, cov2)
        print(f"  {label:10s} first half:  {fmt_weights(wa)}")
        print(f"  {label:10s} second half: {fmt_weights(wb)}")
        print(f"  {label:10s} mean |weight change| between halves: "
              f"{100 * np.mean(np.abs(wa - wb)):.1f} pp")

    print("\nRead: compare the two sensitivity blocks. The portfolio "
          "that\nignores mu (min-vol) should move far less than the "
          "one built on\nmu (max-Sharpe). That stability gap — not "
          "the frontier picture —\nis the defensible result.")


# ---------------------------------------------------------------- tests

def self_tests():
    rng = np.random.default_rng(7)
    # 1. Min-vol of two uncorrelated assets: weight ~ inverse variance.
    cov = np.diag([0.04, 0.01])
    w = min_vol_weights(cov)
    assert abs(w[0] - 0.2) < 1e-4 and abs(w[1] - 0.8) < 1e-4, w
    # 2. Weights are long-only and sum to 1.
    rets = rng.normal(0.0005, 0.01, size=(500, 5))
    mu, cov = annualise(rets)
    for w in (min_vol_weights(cov), max_sharpe_weights(mu, cov)):
        assert abs(w.sum() - 1.0) < 1e-8 and (w >= -1e-9).all(), w
    # 3. Max-Sharpe beats equal weight on in-sample Sharpe (by construction).
    w_ms = max_sharpe_weights(mu, cov)
    w_eq = np.full(5, 0.2)
    assert (portfolio_stats(w_ms, rets)["sharpe"]
            >= portfolio_stats(w_eq, rets)["sharpe"] - 1e-9)
    # 4. Min-vol beats equal weight on in-sample vol (by construction).
    assert (portfolio_stats(min_vol_weights(cov), rets)["ann_vol"]
            <= portfolio_stats(w_eq, rets)["ann_vol"] + 1e-9)
    # 5. Shrinkage keeps the diagonal, scales off-diagonals.
    c = np.array([[0.04, 0.02], [0.02, 0.09]])
    s = shrink_cov(c, 0.2)
    assert abs(s[0, 0] - 0.04) < 1e-12 and abs(s[0, 1] - 0.016) < 1e-12
    # 6. Flat returns: zero vol handled, total return zero.
    flat = np.zeros((100, 3))
    st = portfolio_stats(np.full(3, 1 / 3), flat)
    assert st["total"] == 0.0 and st["max_drawdown"] == 0.0
    print("All 6 self-tests pass.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()
    if args.test:
        self_tests()
    else:
        run(refresh=args.refresh)
