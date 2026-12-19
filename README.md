# alex-finance-lab

[![tests](https://github.com/asalvador-ASIM/alex-finance-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/asalvador-ASIM/alex-finance-lab/actions/workflows/tests.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)
![self-tests 20/20](https://img.shields.io/badge/self--tests-20%2F20%20(rerun%202026--12--19)-16a34a)
![runs offline](https://img.shields.io/badge/data-cached%2C%20runs%20offline-6b7280)
![no forward test registered](https://img.shields.io/badge/forward%20tests-none%20registered-ea580c)
[![License: MIT](https://img.shields.io/badge/license-MIT-2563eb)](LICENSE)

**Alex Salvador — quantitative finance portfolio.** Four small, fully
self-tested projects: an options pricer, a pairs-trading study, a
Markowitz optimizer and a quality screener. The emphasis is process over
performance: rules fixed before results, out-of-sample discipline, and
failures recorded instead of tuned away.

Educational and paper-only. Not financial advice, not a trading signal.

```bash
pip install -r requirements.txt
python3 run_all.py        # 20 self-tests + every analysis + charts, offline
```

## Contents

- [Projects at a glance](#projects-at-a-glance)
- [Results and honest status](#results-and-honest-status)
- [1. Options pricer](#1-options-pricer)
- [2. Pairs trading](#2-pairs-trading)
- [3. Markowitz portfolio optimization](#3-markowitz-portfolio-optimization)
- [4. Quality-at-a-discount screener](#4-quality-at-a-discount-screener)
- [What failed and why](#what-failed-and-why)
- [Reproduce everything](#reproduce-everything)
- [Research rules: pre-registration and kill criteria](#research-rules-pre-registration-and-kill-criteria)
- [Repository layout](#repository-layout)

## Projects at a glance

| Project | Methods | Self-tests |
|---|---|---|
| [`options-pricer-project/`](options-pricer-project/) | Black-Scholes, CRR binomial tree, Monte Carlo (antithetic), Greeks, implied vol | 6/6 |
| [`pairs-trading-project/`](pairs-trading-project/) | Engle-Granger cointegration, ADF (BIC lags), z-score rule, out-of-sample backtest with costs | 5/5 |
| [`markowitz-project/`](markowitz-project/) | Min-vol / max-Sharpe (SLSQP), covariance shrinkage, input-sensitivity tests | 6/6 |
| [`quality-screener/`](quality-screener/) | Five quality gates + four discount tests, fails closed on missing data | 3/3 |

## Results and honest status

Every number below was reproduced by `python3 run_all.py` on 2026-12-19
(Python 3.9.25 and 3.12.3, numpy 2.0.2, scipy 1.13.1) from the cached
data in this repo. Test log: [`docs/TESTING.md`](docs/TESTING.md).
Status detail: [`docs/RESULTS.md`](docs/RESULTS.md).

| Project | Reproduced result | Status |
|---|---|---|
| Options pricer | ATM call (S=K=100, T=0.5, r=5%, σ=20%): Black-Scholes $6.8887, binomial(500) $6.8859, Monte Carlo $6.9044 (SE $0.0220). Put-call parity < 1e-8. | Complete starter. No market-quote comparison yet. |
| Pairs trading | KO/PEP and NVDA/AMD **not cointegrated** (ADF −2.88, −2.34 vs −3.34). Screen of 10 pre-chosen pairs: **1/10 passes** (MA/V, ADF −3.81). MA/V out-of-sample with corrected sizing: 8 trades, +$401.39 (+2.01% of $20,000), max DD −3.43%. | Hedge-sizing bug fixed 2026-12-19; older P&L withdrawn. The out-of-sample window was seen during development, so this is **development data, not a performance claim.** |
| Markowitz | Out-of-sample Sharpe (constant weights, daily rebalanced, zero cost, rf 4%): min-vol 1.35, max-Sharpe 1.09 (1.74 in-sample), equal weight 1.05. | Reproduced exactly. Buy-and-hold and boundary reruns pending. One bullish window. |
| Quality screener | Gates implemented and tested; demo on 16 synthetic tickers. | No real-data backtest. No performance claim. |

No forward test is registered. See
[pre-registration](docs/PREREGISTRATION.md).

## 1. Options pricer

![Options payoff vs Black-Scholes value and gamma surface](docs/assets/options-hero.png)

Three independent pricing methods that must agree. A bug shows up as a
disagreement instead of a good-looking number. The gamma surface shows
why short-dated at-the-money options are the hardest to hedge.
[Project README](options-pricer-project/README.md)

## 2. Pairs trading

![MA/V spread and rolling z-score with out-of-sample trades](docs/assets/pairs-hero.png)

The reel's textbook pairs (KO/PEP, NVDA/AMD) fail cointegration and lose
money out-of-sample. An honest 10-pair screen fixed before seeing results
finds one passer, MA/V. That is about what chance alone would produce at
a 5% test size (≈0.5 false passes expected), so it needs a forward window
before anyone believes it. [Project README](pairs-trading-project/README.md) ·
[Screen write-up](pairs-trading-project/screen-2026-12-02.md)

## 3. Markowitz portfolio optimization

![In-sample efficient frontier with min-vol, max-Sharpe and equal-weight portfolios](docs/assets/markowitz-hero.png)

The optimizer is exact; the inputs are not. Each expected return carries
a 10–17%/yr standard error. Max-Sharpe, which leans hardest on those
inputs, swings 22.0 pp in mean weight between in-sample halves, against
8.6 pp for min-vol. [Project README](markowitz-project/README.md)

## 4. Quality-at-a-discount screener

![Gate funnel on synthetic example input](docs/assets/screener-hero.png)

Alex's 2026-12-08 framework in code. Missing data fails a gate rather
than passing on unknown. The funnel uses **made-up tickers** to
illustrate the gates; it is not a result. [Project README](quality-screener/README.md)

## What failed and why

1. **Pairs hedge sizing was wrong (fixed 2026-12-19).** The backtest sized
   the hedge leg as `shares_x = beta × capital / price_x`. The hedge ratio
   comes from regressing price on price, so it is a *share* ratio; the
   correct hedge is `shares_x = beta × shares_y`. The old code traded a
   position that was not the spread the cointegration test approved, so
   every pairs P&L figure published before 2026-12-19 is withdrawn and not
   quoted anywhere in this repo. A self-test now checks that each trade's
   P&L equals `shares_y × change in spread`, and it fails on the old
   formula. The fix flipped MA/V's out-of-sample sign, which is exactly why
   that window now counts as development data.
2. **The reel's example pairs are not cointegrated.** KO/PEP (correlation
   0.255) and NVDA/AMD (0.787) both fail Engle-Granger at 5% and both lose
   money out-of-sample even with corrected sizing. Correlation is not
   cointegration.
3. **Max-Sharpe does not survive contact with new data.** Its Sharpe falls
   from 1.74 in-sample to 1.09 out-of-sample, because it optimizes the
   noisiest input. Min-vol, which ignores expected returns, holds up best.
4. **A docs error in Markowitz.** The README said "no rebalancing"; the code
   applies constant weights every day (daily rebalancing, zero cost). The
   numbers were right for the code; the description is now corrected.
5. **The cointegration screen was not reproducible.** `screen_pairs.py`
   re-downloaded and overwrote the price cache on every run. It now reads
   the cache by default; `--refresh` is opt-in.
6. **The screener has never met real data.** No fundamentals backtest exists,
   so it makes no performance claim.

## Reproduce everything

```bash
git clone https://github.com/asalvador-ASIM/alex-finance-lab.git
cd alex-finance-lab
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python3 run_all.py            # or: python3 run_all.py --tests
```

`run_all.py` sets `LAB_OFFLINE=1`, so it uses only the cached Yahoo closes
in `*/data/` and fails rather than downloading. It runs the 20 self-tests,
every analysis, and regenerates the four charts in `docs/assets/` via
`scripts/make_charts.py` (byte-identical on rerun on the same machine). Exit code is non-zero
if any step fails.

## Research rules: pre-registration and kill criteria

- Out-of-sample windows that have been looked at are **development data**.
  New performance claims need a forward window registered *before* it
  starts, in Alex's own words: [`docs/PREREGISTRATION.md`](docs/PREREGISTRATION.md).
- Kill criteria are written down before results (same doc). A pair that
  fails cointegration is never traded; a strategy that loses out-of-sample
  after costs is killed, not re-tuned.
- Summer 2027 sells process, not performance.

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
