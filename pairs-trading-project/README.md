# Pairs Trading

![MA/V spread and rolling z-score](../docs/assets/pairs-hero.png)

An Engle-Granger cointegration test, a z-score spread rule and an
out-of-sample backtest with costs, run on cached Yahoo Finance closes.
I tested the two textbook pairs, then screened ten more that I picked
before seeing any result.

Project idea from Mariana Antaya's (@mar_antaya) "Financial Engineering:
Projects I wish I did sooner", part 1. The options pricer from the same
list is in [`../options-pricer-project/`](../options-pricer-project/).

**Status (2026-12-19):** I fixed a hedge-sizing bug and reran every
backtest on the cached data. All P&L figures published before 2026-12-19
used the wrong sizing and are withdrawn; only the corrected rerun is
quoted. See [What failed and why](../README.md#what-failed-and-why).
Self-tests 5/5.

## Run it

```bash
python3 pairs_trading.py                 # KO / PEP
python3 pairs_trading.py --pair NVDA AMD
python3 pairs_trading.py --test          # 5 self-tests on synthetic data
python3 screen_pairs.py                  # 10-pair screen, cached data
```

`--refresh` (either script) re-downloads from Yahoo and **overwrites the
cache**, which changes every number below. `LAB_OFFLINE=1` blocks
downloads; `python3 ../run_all.py` sets it automatically.

| File | Contents |
|---|---|
| `pairs_trading.py` | Engle-Granger test, z-score rule, out-of-sample backtest with costs, self-tests |
| `screen_pairs.py` | 10-pair cointegration screen; write-up in `screen-2026-12-02.md` |
| `data/*.json` | Cached daily closes, 1,254 days each. KO, PEP, NVDA, AMD fetched 2026-12-01 (2021-12-02 to 2026-12-01); the 20 screen tickers fetched 2026-12-02 (2021-12-03 to 2026-12-02) |

## Results

**Neither textbook pair is cointegrated, and both lose money
out-of-sample.**

Corrected-sizing rerun, 2026-12-19, cached data:

| Pair (y / x) | In-sample correlation | Engle-Granger ADF | Cointegrated at 5%? | Out-of-sample net P&L | Max drawdown |
|---|---|---|---|---|---|
| PEP / KO | 0.255 | −2.88 (crit −3.34) | No | −$1,284.73 (−6.42%, 7 trades) | −10.11% |
| AMD / NVDA | 0.787 | −2.34 (crit −3.34) | No | −$6,367.24 (−31.84%, 6 trades) | −55.93% |

- **Windows:** the hedge ratio is fitted on the first 60% (2021-12-02 to
  2024-11-27) and traded on the last 40% (2024-11-29 to 2026-12-01).
- **Rule:** enter at |z| > 2 on a 60-day rolling z-score of the spread,
  exit at |z| < 0.5, executed at the next close.
- **Sizing:** $10,000 of y per trade, hedged with beta × shares_y of x,
  so the position is exactly the tested spread.
- **Costs:** 5 bps of each leg's traded notional, on entry and exit.
  Percentages are of the $20,000 starting account.

Most of the NVDA/AMD loss is one trade: short the spread from 2026-04-17
to 2026-07-17, −$7,798.97 net, while NVDA pulled away from AMD. There is
deliberately no stop-loss, so the cost of trading a non-cointegrated
spread stays visible.

Both pairs fail cointegration, so under my
[kill criteria](../docs/PREREGISTRATION.md) they should never be traded.
The backtest exists only to show what that rule saves.

The 10-pair screen found one pair that passes, MA/V. Its results and why
they are not a performance claim are in
[`screen-2026-12-02.md`](screen-2026-12-02.md).

## Design notes

1. **Correlation is not cointegration.** NVDA/AMD correlate at 0.787 and
   still fail. Cointegration requires the spread itself to be stationary,
   which is what justifies a mean-reversion trade.
2. **Stricter critical value.** The ADF statistic on the residuals is
   compared with the Engle-Granger value (−3.34 at 5%), not the plain ADF
   value, because the hedge ratio was fitted to the same data.
3. **No lookahead.** Signals use the close on day t and execute at the
   close on day t+1. The hedge ratio comes from the in-sample slice only.
4. **Sizing matches the test.** beta comes from regressing price on
   price, so it is a share ratio and the hedge is beta × shares_y. The
   earlier beta × capital / price_x traded a different position; a
   self-test now guards this.
5. **Known limits.** The hedge ratio drifts, a spread can keep widening
   (NVDA/AMD, −55.93% drawdown) and no slippage is modelled. Closes are
   Yahoo's split-adjusted `close`, not dividend-adjusted `adjclose`; they
   differ by a few tenths of a percent (NVDA 2024-06-05: $122.44 vs
   $122.09), so dividends are a small unmodelled drag on both legs.

## Next steps

1. **Cointegration screen:** done, see `screen-2026-12-02.md`.
2. **Rolling hedge ratio:** re-fit beta on a trailing window and measure
   whether it helps.
3. **Spread stop:** exit at |z| > 4 and report what it costs on trades that
   would have recovered.
4. **Half-life exits:** use the in-sample half-life (30.1 days for KO/PEP,
   50.7 for NVDA/AMD) instead of a fixed exit threshold.

## Scope

Paper research only. No live data feed, no orders, not financial advice.
Numbers above are for the cached data dated 2026-12-01/02; a `--refresh`
changes them.
