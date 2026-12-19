# Markowitz Portfolio Optimization — Project 3

Third portfolio project, from Nishant Gaire's (@nishantaqc) reel
(shared 2026-12-04). Projects 1–2: options pricer, pairs trading.
Built to look good to an employer / Eller College — which here means
showing the method *and* its failure mode, not just a frontier plot.

**Learning/portfolio project only. Not financial advice, not a
recommendation to hold these weights.**

![In-sample efficient frontier](../docs/assets/markowitz-hero.png)

## Run it

```
python3 markowitz.py            # full run on cached data
python3 markowitz.py --test     # 6 self-tests (synthetic)
python3 markowitz.py --refresh  # re-download prices (overwrites the cache)
```

## Method

- Universe pre-chosen, one large cap per sector: AAPL, JPM, XOM,
  JNJ, WMT, CAT, HD, LLY. Daily closes 2021-12-06 → 2026-12-02
  (1,253 return days; Yahoo cache in `data/`, split-adjusted, not
  dividend-adjusted).
- Expected returns (mu) and covariance estimated on the in-sample
  first 60% only (→ 2024-11-29), annualised at 252 days.
- Three long-only, fully-invested portfolios solved on those
  estimates (SciPy SLSQP): minimum-volatility, maximum-Sharpe
  (risk-free assumed 4%, stated), plus a min-vol variant with the
  covariance shrunk 20% toward its diagonal. Equal weight is the
  benchmark — it uses no estimates at all.
- Weights held constant out-of-sample on the last 40%
  (2024-12-02 → 2026-12-02): `portfolio_stats` applies the same
  weights to every day's returns, which is a portfolio **rebalanced
  back to target daily at zero cost**. No costs or taxes. A
  buy-and-hold (drifting-weight) variant has not been run.

## Results (run 2026-12-04; reproduced exactly 2026-12-19)

Method for every out-of-sample number below: constant weights,
daily rebalanced, zero costs, risk-free 4%, split-adjusted closes.
Boundary rerun still pending (see `docs/RESULTS.md`).

In-sample mu ranged from JNJ 0.4%/yr to LLY 43.7%/yr — with a
standard error on each mu estimate of roughly **10–17%/yr**. The
error bars are wider than most differences between the inputs.
That one line is the project.

Weights: min-vol put 42.4% in JNJ and 21.4% in WMT; max-Sharpe
concentrated in LLY 37.0%, WMT 34.7%, XOM 15.8%, CAT 12.5% and
zeroed the other four.

| Portfolio | In-sample Sharpe | OOS return/yr | OOS vol | OOS Sharpe | OOS max DD |
|---|---|---|---|---|---|
| Minimum volatility | 0.85 | 24.3% | 15.0% | 1.35 | −13.7% |
| Min-vol, shrunk cov | 0.88 | 23.6% | 14.9% | 1.32 | −14.1% |
| Maximum Sharpe | 1.74 | 26.2% | 20.3% | 1.09 | −17.7% |
| Equal weight | 1.12 | 20.4% | 15.6% | 1.05 | −17.7% |

Everything made money out-of-sample — that window was a bull
market, so return alone proves nothing. What moved is the
*risk-adjusted* ranking: max-Sharpe's Sharpe collapsed from 1.74
in-sample to 1.09 out-of-sample and its realised vol jumped from
16.5% to 20.3%, while min-vol delivered the best OOS Sharpe
(1.35) at the lowest vol. The optimizer that leaned hardest on
the noisiest input (mu) degraded most.

## Sensitivity — the defensible result

1. **Mu stress:** shift mu 2%/yr against the max-Sharpe picks
   (picks −2%, rejects +2%) and JPM jumps from 0% to 5.1% of the
   portfolio. A 2% input change — a fraction of mu's 10–17%
   standard error — rewrites the portfolio.
2. **Split-half:** re-estimate on each half of the in-sample
   window separately. Max-Sharpe goes from 61% LLY / 39% XOM
   (first half) to 46.9% WMT / 24.0% JPM / 11.9% LLY (second
   half) — mean weight change **22.0 percentage points**.
   Min-vol's mean change is **8.6 pp**. The portfolio that
   ignores mu is roughly 2.5× more stable than the one built on it.

## What to say in an interview

- "The optimizer is exact; the inputs are not. Mu from history has
  a 10–17%/yr standard error here, so max-Sharpe is mostly
  optimising estimation error — Michaud's error-maximisation
  point, shown on real data."
- "Min-vol only needs the covariance, which is estimated far more
  precisely, and it won out-of-sample on Sharpe and drawdown."
- "Equal weight is a serious benchmark (DeMiguel et al. 2009):
  it beat nothing here on Sharpe, but it never concentrated or
  zeroed a holding based on a noisy mean."
- Extensions if asked: Ledoit–Wolf shrinkage instead of flat 20%,
  Black–Litterman (start from market-implied returns, tilt with
  views), resampling, weight caps, dividend-adjusted returns,
  rebalancing with costs.

## Caveats

- One universe, one split, one (bullish) OOS window. Not evidence
  min-vol always wins.
- Split-adjusted closes only — dividend payers (JNJ, XOM) are
  understated, which biases mu against exactly the defensive names.
- Constant weights rebalanced daily at zero cost (real rebalancing
  costs money); no transaction costs or taxes.
- Risk-free 4% is an assumption; Sharpe rankings are mildly
  sensitive to it.
- This is a textbook exercise on 8 stocks. It is **not** an
  allocation plan for real money — position sizing, diversification
  across asset classes, horizon, and behaviour under fear are
  separate questions the optimizer does not answer.
