# Results — status 2026-12-19

All numbers here were reproduced on 2026-12-19 by `python3 run_all.py`
(offline, cached data; Python 3.9.25 and 3.12.3, numpy 2.0.2,
scipy 1.13.1). Anything not reproduced is marked *pending*.

## Options pricer — complete starter

- Self-tests 6/6: textbook values, put-call parity, Greeks signs,
  binomial convergence, Monte Carlo within 2 SE, implied-vol round trip.
- Demo (S=K=100, T=0.5, r=5%, σ=20%): call BS $6.8887, binomial(500)
  $6.8859, Monte Carlo $6.9044 (SE $0.0220); put BS $4.4197, binomial
  $4.4169, MC $4.4279 (SE $0.0151).
- Pending: dividends, American exercise, real-quote comparison.

## Pairs trading — sizing fixed, development data only

- **Bug fixed 2026-12-19:** hedge sized as `beta × capital / price_x`;
  corrected to `beta × shares_y` (`hedge_shares()` in `pairs_trading.py`,
  covered by `test_hedge_sizing_trades_the_spread`). Costs are now 5 bps of
  each leg's actual traded notional. All P&L published before this date is
  withdrawn and is not quoted anywhere.
- Cointegration (unaffected by sizing): KO/PEP ADF −2.88, NVDA/AMD −2.34,
  both fail vs −3.34. Screen of 10 pre-chosen pairs: 1/10 passes (MA/V,
  ADF −3.81, half-life 17.9 d).
- Corrected out-of-sample backtests (rule: |z| > 2 entry, |z| < 0.5 exit,
  60-day window, next-close execution, $10,000 of y per trade hedged with
  beta × shares_y of x, 5 bps per leg; % is of the $20,000 starting
  account):

  | Pair (y / x) | Cointegrated? | Trades | Win rate | Net P&L | Max DD |
  |---|---|---|---|---|---|
  | PEP / KO | No — should not be traded | 7 | 57% | −$1,284.73 (−6.42%) | −10.11% |
  | AMD / NVDA | No — should not be traded | 6 | 67% | −$6,367.24 (−31.84%) | −55.93% |
  | MA / V | Yes | 8 | 62% | +$401.39 (+2.01%) | −3.43% |

- **Why MA/V is not a result:** the out-of-sample window (2024-12-02 →
  2026-12-02) was examined during development under the buggy sizing, the
  sample is 8 trades, and 1 pass in 10 tests is about what chance produces
  at 5%. Its sign changed with the bug fix. It counts as development data.
  A claim would need a forward window registered in advance (none is).

## Markowitz — reproduced exactly; method stated

- Method actually computed: constant weights applied every day (i.e.
  daily rebalanced to target), zero costs/taxes, rf 4%, split-adjusted
  closes, in-sample 2021-12-06 → 2024-11-29, out-of-sample 2024-12-02 →
  2026-12-02.
- Out-of-sample: min-vol 24.29%/yr, vol 15.00%, Sharpe 1.35, max DD
  −13.69%; shrunk min-vol 23.55% / 14.85% / 1.32 / −14.08%; max-Sharpe
  26.19% / 20.28% / 1.09 / −17.67%; equal weight 20.40% / 15.59% / 1.05 /
  −17.68%.
- Pending: buy-and-hold (drifting weights) variant, rebalancing with
  costs, boundary rerun. The previous README's "no rebalancing" wording
  was wrong and is corrected.

## Quality screener — code only

- Self-tests 3/3. Framework applied manually Dec 2026 (Adobe probation,
  Zoetis/lululemon watch, paper only). No backtest, no performance claim.
  The README funnel uses synthetic tickers.
