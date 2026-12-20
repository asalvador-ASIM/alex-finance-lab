# alex-finance-lab

**Quant finance in Python: options pricing, pairs trading, portfolio optimization and equity screening, each self-tested and reproducible with one command.**

[![tests 20/20 (CI)](https://img.shields.io/github/actions/workflow/status/asalvador-ASIM/alex-finance-lab/tests.yml?branch=main&label=tests%2020%2F20)](https://github.com/asalvador-ASIM/alex-finance-lab/actions/workflows/tests.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![runs offline](https://img.shields.io/badge/data-cached%2C%20runs%20offline-6b7280)
![no forward test registered](https://img.shields.io/badge/forward%20tests-none%20registered-ea580c)
[![License: MIT](https://img.shields.io/badge/license-MIT-2563eb)](LICENSE)

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="#1-options-pricer"><img src="docs/assets/options-hero.png" alt="Options payoff vs Black-Scholes value and gamma surface"></a>
      <br><b>Options pricer.</b> Black-Scholes, binomial tree and Monte Carlo prices agree (Monte Carlo within 2 standard errors); Greeks and implied vol.
    </td>
    <td width="50%" valign="top">
      <a href="#2-pairs-trading"><img src="docs/assets/pairs-hero.png" alt="MA/V spread and rolling z-score"></a>
      <br><b>Pairs trading.</b> Engle-Granger cointegration screen and an out-of-sample z-score backtest with costs.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="#3-markowitz-portfolio-optimization"><img src="docs/assets/markowitz-hero.png" alt="In-sample efficient frontier"></a>
      <br><b>Markowitz optimizer.</b> Min-vol and max-Sharpe portfolios, tested out-of-sample and stress-tested on their inputs.
    </td>
    <td width="50%" valign="top">
      <a href="#4-quality-at-a-discount-screener"><img src="docs/assets/screener-hero.png" alt="Screener gate funnel on synthetic input"></a>
      <br><b>Quality screener.</b> Five quality gates and four discount tests that fail closed on missing data.
    </td>
  </tr>
</table>

Reproduce everything (20 self-tests, every analysis, all charts; offline):

```bash
git clone https://github.com/asalvador-ASIM/alex-finance-lab.git && cd alex-finance-lab
pip install -r requirements.txt && python3 run_all.py
```

I build small models I can verify, fix my rules before looking at
results, and record what fails instead of tuning it away. Every chart and
number here is regenerated from the code and the cached data in this repo.

Educational and paper-only. Not financial advice, not a trading signal.

## Contents

- [Results and status](#results-and-status)
- [1. Options pricer](#1-options-pricer)
- [2. Pairs trading](#2-pairs-trading)
- [3. Markowitz portfolio optimization](#3-markowitz-portfolio-optimization)
- [4. Quality-at-a-discount screener](#4-quality-at-a-discount-screener)
- [What failed and why](#what-failed-and-why)
- [Reproduce everything](#reproduce-everything)
- [Research rules](#research-rules)
- [Repository layout](#repository-layout)

## Results and status

Every number below was reproduced by `python3 run_all.py` on 2026-12-19
(Python 3.9.25 and 3.12.3, numpy 2.0.2, scipy 1.13.1) from the cached
data in this repo. Test log: [`docs/TESTING.md`](docs/TESTING.md). Detail:
[`docs/RESULTS.md`](docs/RESULTS.md).

| Project | Reproduced result | Status |
|---|---|---|
| Options pricer | ATM call (S=K=100, T=0.5, r=5%, σ=20%): Black-Scholes $6.8887, binomial(500) $6.8859, Monte Carlo $6.9044 (SE $0.0220). Put-call parity < 1e-8. | Complete starter. No market-quote comparison yet. Self-tests 6/6. |
| Pairs trading | KO/PEP and NVDA/AMD **not cointegrated** (ADF −2.88, −2.34 vs −3.34). Screen of 10 pre-chosen pairs: **1/10 passes** (MA/V, ADF −3.81). MA/V with corrected sizing, on already-seen development data: 8 trades, +$401.39 (+2.01% of $20,000), max DD −3.43%; not evidence of an edge. | Hedge-sizing bug fixed 2026-12-19; older P&L withdrawn. The out-of-sample window was seen during development, so this is **development data, not a performance claim.** Self-tests 5/5. |
| Markowitz | Out-of-sample Sharpe (constant weights, daily rebalanced, zero cost, rf 4%): min-vol 1.35, max-Sharpe 1.09 (1.74 in-sample), equal weight 1.05. | Reproduced exactly. Buy-and-hold and boundary reruns pending. One bullish window. Self-tests 6/6. |
| Quality screener | Gates implemented and tested; demo on 16 synthetic tickers. | No real-data backtest, no performance claim. Self-tests 3/3. |

No forward test is registered; see [pre-registration](docs/PREREGISTRATION.md).

## 1. Options pricer

![Options payoff vs Black-Scholes value and gamma surface](docs/assets/options-hero.png)

Black-Scholes, a CRR binomial tree and antithetic Monte Carlo, plus Greeks
and implied vol. The three methods must agree, so a bug shows up as a
disagreement. The gamma surface shows why short-dated at-the-money options
are the hardest to hedge.
[Project README](options-pricer-project/README.md)

## 2. Pairs trading

![MA/V spread and rolling z-score with out-of-sample trades](docs/assets/pairs-hero.png)

Engle-Granger cointegration (ADF with BIC lag selection), a z-score rule
and an out-of-sample backtest with costs. The textbook pairs (KO/PEP,
NVDA/AMD) fail cointegration and lose money out-of-sample. A 10-pair
screen I fixed before seeing results finds one passer, MA/V, which is
about what chance produces at a 5% test size (≈0.5 false passes expected).
It needs a registered forward window before it means anything.
[Project README](pairs-trading-project/README.md) ·
[Screen write-up](pairs-trading-project/screen-2026-12-02.md)

## 3. Markowitz portfolio optimization

![In-sample efficient frontier with min-vol, max-Sharpe and equal-weight portfolios](docs/assets/markowitz-hero.png)

Long-only min-vol and max-Sharpe portfolios (SciPy SLSQP), covariance
shrinkage and input-sensitivity tests. The optimizer is exact; the inputs
are not. Each expected return carries a 10-17%/yr standard error, and
max-Sharpe, which leans hardest on those inputs, swings 22.0 pp in mean
weight between in-sample halves against 8.6 pp for min-vol (in-sample
2021-12-06 to 2024-11-29; rerun 2026-12-19).
[Project README](markowitz-project/README.md)

## 4. Quality-at-a-discount screener

![Gate funnel on synthetic example input](docs/assets/screener-hero.png)

My 2026-12-08 quality-at-a-discount framework in code. Missing data fails
a gate instead of passing on unknown. The funnel uses **made-up tickers**
to illustrate the gates; it is not a result.
[Project README](quality-screener/README.md)

## What failed and why

Figures in this section are from the 2026-12-19 rerun on cached data.

1. **Pairs hedge sizing was wrong (fixed 2026-12-19).** The backtest sized
   the hedge leg as `shares_x = beta × capital / price_x`. beta comes from
   regressing price on price, so it is a *share* ratio and the correct
   hedge is `shares_x = beta × shares_y`. The old code traded a position
   other than the spread the cointegration test approved, so every pairs
   P&L figure published before 2026-12-19 is withdrawn and not quoted
   anywhere here. A self-test now checks that each trade's P&L equals
   `shares_y × change in spread`, and it fails on the old formula. The fix
   flipped MA/V's out-of-sample sign, which is why that window now counts
   as development data.
2. **The textbook pairs are not cointegrated.** KO/PEP (correlation 0.255)
   and NVDA/AMD (0.787) both fail Engle-Granger at 5% and both lose money
   out-of-sample even with corrected sizing.
3. **Max-Sharpe did not hold up out-of-sample.** Its Sharpe fell from 1.74
   in-sample to 1.09 out-of-sample because it optimizes the noisiest
   input. Min-vol, which ignores expected returns, held up best.
4. **The Markowitz docs were wrong about rebalancing.** They said "no
   rebalancing", but the code applies constant weights every day (daily
   rebalancing at zero cost). The numbers matched the code; the
   description is now corrected.
5. **The cointegration screen was not reproducible.** `screen_pairs.py`
   re-downloaded and overwrote the price cache on every run. It now reads
   the cache by default, and `--refresh` is opt-in.
6. **The screener has never met real data.** There is no fundamentals
   backtest, so it makes no performance claim.

## Reproduce everything

```bash
git clone https://github.com/asalvador-ASIM/alex-finance-lab.git
cd alex-finance-lab
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python3 run_all.py            # or: python3 run_all.py --tests
```

`run_all.py` sets `LAB_OFFLINE=1`, so it uses only the cached Yahoo closes
in `*/data/` and fails instead of downloading. It runs the 20 self-tests
and every analysis, and regenerates the four charts in `docs/assets/` with
`scripts/make_charts.py` (byte-identical on rerun on the same machine).
The exit code is non-zero if any step fails.

## Research rules

- An out-of-sample window that has been looked at is **development
  data**. A performance claim needs a forward window registered before it
  starts: [`docs/PREREGISTRATION.md`](docs/PREREGISTRATION.md).
- Kill criteria are written down before results (same document). A pair
  that fails cointegration is never traded, and a strategy that loses
  out-of-sample after costs is killed, not re-tuned.
- The goal is a sound process, not a headline return.

## Repository layout

```
options-pricer-project/   options_pricer.py, README
pairs-trading-project/    pairs_trading.py, screen_pairs.py, data/ (24 tickers), screen write-up
markowitz-project/        markowitz.py, data/ (8 tickers)
quality-screener/         screener.py, examples/sample_synthetic.csv
scripts/make_charts.py    regenerates docs/assets/*.png
docs/                     RESULTS, TESTING, PREREGISTRATION, assets/
run_all.py                one-command offline run
requirements.txt          pinned: numpy 2.0.2, scipy 1.13.1, matplotlib 3.9.4
LICENSE                   MIT
```

Code is released under the [MIT License](LICENSE). Copyright (c) 2026 Alex Salvador.
