# Markowitz Portfolio Optimization

![In-sample efficient frontier](../docs/assets/markowitz-hero.png)

Mean-variance optimization on eight large caps, tested out-of-sample and
stress-tested on its inputs. The optimizer is exact; the inputs are not,
and this project measures how much that matters.

Project idea from Nishant Gaire's (@nishantaqc) project list, shared
2026-12-04.

**Status:** run 2026-12-04, all numbers reproduced exactly on 2026-12-19.
Self-tests 6/6. Buy-and-hold variant and boundary rerun pending.

## Run it

```bash
python3 markowitz.py            # full run on cached data
python3 markowitz.py --test     # 6 self-tests (synthetic)
python3 markowitz.py --refresh  # re-download prices (overwrites the cache)
```

## Method

- **Universe**, chosen before any result, one large cap per sector: AAPL,
  JPM, XOM, JNJ, WMT, CAT, HD, LLY. Daily closes 2021-12-06 to 2026-12-02
  (1,253 return days; Yahoo cache in `data/`, split-adjusted, not
  dividend-adjusted).
- **Estimates:** expected returns (mu) and covariance from the in-sample
  first 60% only (to 2024-11-29), annualized at 252 days.
- **Portfolios**, long-only and fully invested, solved with SciPy SLSQP:
  minimum volatility, maximum Sharpe (risk-free 4%), and min-vol with the
  covariance shrunk 20% toward its diagonal. Equal weight is the benchmark
  and uses no estimates.
- **Out-of-sample** on the last 40% (2024-12-02 to 2026-12-02):
  `portfolio_stats` applies the same weights to every day's returns, so
  each portfolio is **rebalanced to target daily at zero cost**. No costs
  or taxes. A buy-and-hold (drifting-weight) variant has not been run.

## Results

In-sample mu ranges from 0.4%/yr (JNJ) to 43.7%/yr (LLY), and each
estimate has a standard error of roughly **10-17%/yr**. The error bars
are wider than most of the differences between the inputs.

Min-vol puts 42.4% in JNJ and 21.4% in WMT. Max-Sharpe concentrates in
LLY 37.0%, WMT 34.7%, XOM 15.8% and CAT 12.5%, and zeroes the other four.

Method for every out-of-sample number below: constant weights, daily
rebalanced, zero costs, risk-free 4%, split-adjusted closes, cached data;
run 2026-12-04, reproduced exactly 2026-12-19.

| Portfolio | In-sample Sharpe | OOS return/yr | OOS vol | OOS Sharpe | OOS max DD |
|---|---|---|---|---|---|
| Minimum volatility | 0.85 | 24.3% | 15.0% | 1.35 | −13.7% |
| Min-vol, shrunk cov | 0.88 | 23.6% | 14.9% | 1.32 | −14.1% |
| Maximum Sharpe | 1.74 | 26.2% | 20.3% | 1.09 | −17.7% |
| Equal weight | 1.12 | 20.4% | 15.6% | 1.05 | −17.7% |

Every portfolio made money out-of-sample, but the window was a bull
market, so return alone shows nothing. The risk-adjusted ranking is what
moved: max-Sharpe fell from 1.74 in-sample to 1.09 out-of-sample and its
realized vol rose from 16.5% to 20.3%. Min-vol had the best out-of-sample
Sharpe (1.35) at the lowest vol. The portfolio that leaned hardest on the
noisiest input degraded most.

## Sensitivity

1. **Mu stress:** shifting mu 2%/yr against the max-Sharpe picks (picks
   −2%, rejects +2%) moves JPM from 0% to 5.1%. A 2% change, a fraction
   of the 10-17% standard error, rewrites the portfolio.
2. **Split-half:** re-estimating on each half of the in-sample window
   moves max-Sharpe from 61% LLY / 39% XOM to 46.9% WMT / 24.0% JPM /
   11.9% LLY, a mean weight change of **22.0 percentage points**. Min-vol
   changes **8.6 pp**, so the portfolio that ignores mu is about 2.5×
   more stable.

## Takeaways

- Max-Sharpe mostly optimizes estimation error when mu has a 10-17%/yr
  standard error (Michaud's error-maximization point, on real data).
- Min-vol needs only the covariance, which is estimated far more
  precisely. It had the best out-of-sample Sharpe and drawdown here.
- Equal weight (DeMiguel et al. 2009) had the lowest out-of-sample Sharpe
  here, but it never concentrated in or zeroed a holding based on a noisy
  mean.

## Next steps

Ledoit-Wolf shrinkage instead of a flat 20%, Black-Litterman, resampling,
weight caps, dividend-adjusted returns, and rebalancing with costs.

## Caveats

- One universe, one split, one bullish out-of-sample window. Not evidence
  that min-vol always wins.
- Split-adjusted closes understate dividend payers (JNJ, XOM), which
  biases mu against the defensive names.
- Daily rebalancing at zero cost; real rebalancing costs money.
- Risk-free 4% is an assumption, and every Sharpe ratio depends on it.
- A textbook exercise on 8 stocks, not an allocation plan. Position
  sizing, asset-class diversification and horizon are outside its scope.
