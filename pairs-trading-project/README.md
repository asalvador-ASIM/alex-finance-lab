# Pairs Trading — Project 2

**Source:** Mariana Antaya (@mar_antaya), "Financial Engineering / Projects
I wish I did sooner," Part 1 — project 2 of 2. Project 1 (options
pricer) is in `../options-pricer-project/`.

**Goal (Alex's words, 2026-12-01):** build projects that would look good
to an employer or to Eller College for getting into finance.

**Status:** starter built and verified, 2026-12-01. Run it, then decide
what to do with the result — the result is the interesting part.

## What is here

| File | What it is |
|---|---|
| `pairs_trading.py` | The strategy. Engle-Granger cointegration test, z-score spread rule, out-of-sample backtest with costs. |
| `data/*.json` | Cached daily closes (Yahoo Finance, fetched 2026-12-01): KO, PEP, NVDA, AMD, 2021-12-02 → 2026-12-01, 1,254 days each. |
| `README.md` | This file: how to run it, what the result means, what to defend. |

## Run it

```bash
python3 pairs_trading.py                 # KO / PEP (the reel's example)
python3 pairs_trading.py --pair NVDA AMD # the reel's other example
python3 pairs_trading.py --test          # 4 self-tests on synthetic data
python3 pairs_trading.py --refresh       # re-download prices
```

## The headline result (run 2026-12-01, verified)

**Neither of the reel's example pairs is cointegrated — and both lose
money out-of-sample.** That is a finding, not a bug in the code.

| Pair | In-sample correlation | Engle-Granger ADF | Cointegrated at 5%? | Out-of-sample P&L | Max drawdown |
|---|---|---|---|---|---|
| KO / PEP | 0.255 | −2.88 (crit −3.34) | No | −$1,846 (−9.2%, 7 trades) | −12.1% |
| NVDA / AMD | 0.787 | −2.34 (crit −3.34) | No | −$6,827 (−34.1%, 6 trades) | −56.9% |

In-sample is the first 60% (2021-12-02 → 2024-11-27), where the hedge
ratio is fitted. Out-of-sample is the last 40% (2024-11-29 →
2026-12-01), which the fit never saw. Rule: enter at |z| > 2 on a
60-day rolling spread z-score, exit at |z| < 0.5, executed at the
next close, $10,000 per side, 5 bps per leg per trade.

The NVDA/AMD loss is mostly one trade: short the spread
2026-04-17 → 2026-07-17, −$7,789, while NVDA ran away from AMD.
There is no stop-loss in this starter — that is deliberate, so the
cost of trading a non-cointegrated spread is visible instead of
hidden by a risk control added after the fact.

## Why this is a good portfolio piece anyway

The reel's pitch is "find two assets that move together and trade the
spread." The naive version — pick a correlated pair, backtest it
in-sample — would have looked fine. Doing it properly kills the idea:

1. **Correlation is not the test.** NVDA/AMD correlate at 0.787 and
   still fail cointegration. Two stocks can be highly correlated and
   drift apart forever.
2. **The test comes before the trade.** Engle-Granger says neither
   spread mean-reverts, so the z-score rule has no reason to work.
   The backtest then shows what happens when you trade it anyway.
3. **Out-of-sample is the only test that counts.** The hedge ratio
   was fitted on 2021–2024 and traded on 2024–2026. Tuning the
   z-thresholds until the backtest passes would be overfitting —
   the README in the pricer project says the same thing, and it
   applies here more.

A failed test with a written reason is a better portfolio piece than
a backtest that only works in-sample. In an interview, the story is:
"I tested the textbook example properly and it failed — here's the
statistic, here's the loss, here's why."

## What to be able to defend (the interview test)

1. **Cointegration vs correlation:** correlation measures co-movement;
   cointegration means the spread itself is stationary. Only the
   second justifies a mean-reversion trade. The ADF statistic on the
   spread residuals (−2.88 / −2.34) is judged against the stricter
   Engle-Granger critical value (−3.34 at 5%), not the plain ADF
   value, because the hedge ratio was fitted to the same data.
2. **No lookahead:** signals use the close at day t and execute at
   the close of day t+1. The hedge ratio comes from the in-sample
   slice only.
3. **Costs are in the number:** 5 bps per leg per trade, $20 per
   round trip on $20,000 notional. No slippage is modelled — say so.
4. **What breaks it:** the hedge ratio is not stable (a pair that
   was cointegrated can stop being one), the spread can keep
   widening (NVDA/AMD, −56.9% drawdown), and the closes used are
   Yahoo's split-adjusted `close`, not dividend-adjusted `adjclose`
   — the two differ by a few tenths of a percent (e.g. NVDA
   2024-06-05: close $122.44 vs adjclose $122.09), so dividends
   are a small unmodelled drag on both legs.

## Extensions that make it stronger (in order)

1. **Screen honestly for a cointegrated pair:** test a small set of
   candidate pairs, report all of them — pass and fail — and trade
   only one that passes. Do not cherry-pick the winner after the fact.
2. **Rolling hedge ratio:** re-fit beta on a trailing window instead
   of one fixed in-sample fit, and show whether that helps or hurts.
3. **A stop on the spread:** cap the loss per trade (e.g. exit at
   |z| > 4) and say what it costs in the trades that would have
   recovered.
4. **Half-life-based exits:** use the spread's estimated half-life
   (30 days for KO/PEP, 51 for NVDA/AMD in-sample) to set the exit
   instead of a fixed z-threshold, and compare.

## What this is not

- Not financial advice, not a trading signal, and not a recommendation
  to trade anything. No live data feed, no orders, paper only.
- Not connected to the firm's asim-bench work or its COO — this is a
  separate learning/portfolio project.
- The Yahoo data is split-adjusted `close` (not dividend-adjusted
  `adjclose`); the cache in `data/` is dated 2026-12-01. Re-run with
  `--refresh` before quoting any number from it.
