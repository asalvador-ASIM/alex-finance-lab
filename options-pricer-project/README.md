# Options Pricer — Project 1

**Source:** Mariana Antaya (@mar_antaya), "Financial Engineering / Projects I
wish I did sooner," Part 1 — project 1 of 2. The other project in the reel
is a pairs-trading strategy; that is Project 2, not built here.

**Goal (Alex's words, 2026-12-01):** build projects that would look good to
an employer or to Eller College for getting into finance.

**Status:** starter built and verified, 2026-12-01. Run it, then extend it —
the extensions below are the part that makes it employer-proof.

## What is here

| File | What it is |
|---|---|
| `options_pricer.py` | The pricer. Black-Scholes, binomial tree, Monte Carlo, Greeks, implied vol. |
| `README.md` | This file: how to run it, what to defend, what to build next. |

## Run it

```bash
python3 options_pricer.py          # demo: one ATM option, all three methods
python3 options_pricer.py --test   # 6 self-tests (must all pass)
```

Demo case (S=$100, K=$100, T=0.5 yr, r=5%, σ=20%), verified 2026-12-01:

- Call: Black-Scholes **$6.8887**, binomial (500 steps) **$6.8859**,
  Monte Carlo **$6.9044** (SE $0.0220) — all three agree.
- Put: Black-Scholes **$4.4197**, binomial **$4.4169**,
  Monte Carlo **$4.4279** (SE $0.0151).
- Greeks (call): delta +0.5977, gamma 0.0274, vega $0.2736 per vol point,
  theta −$0.0222/day, rho +$0.2644 per rate point.
- Put-call parity holds to <1e-8, and implied vol round-trips exactly
  (price at 20% vol implies 20.0000%).

## Why this order, not pairs trading first

The pricer is self-contained and verifiable: three independent methods must
converge on the same price, so a bug shows up as a disagreement instead of
a good-looking backtest. Pairs trading (Project 2) is the harder second
build — it only impresses if it has cointegration testing, a z-score rule,
transaction costs, and an out-of-sample test; a naive correlated-pair
backtest is the trap to avoid.

## What to be able to defend (the interview test)

1. **Assumptions:** European exercise only, constant r and σ, no dividends,
   lognormal underlying, no jumps, no fees. Say them before anyone asks.
2. **Why three methods?** Closed form is fast but only works for the
   textbook case; the tree handles early exercise later; Monte Carlo
   handles path-dependent payoffs later. Agreement between them is the
   validation.
3. **Greeks in plain words:** delta = price move per $1 in the stock;
   gamma = how fast delta itself moves; vega = price move per vol point;
   theta = what the option loses per day; rho = sensitivity to rates.
4. **What breaks it:** volatility is not constant (the smile), real
   returns have fat tails, and American options can be exercised early —
   none of those are in this version, by design.

## Extensions that make it stronger (in order)

1. **Dividends:** add a continuous yield q (or discrete dividends) and
   re-run the convergence check — the three methods must still agree.
2. **American pricing:** binomial tree with early exercise at each node;
   show an American put is worth more than its European twin, and say why.
3. **Volatility smile:** price the same expiry across strikes, back out
   implied vol per strike, and plot it. Explain in one paragraph why the
   smile exists instead of pretending σ is one number.
4. **Real data, one comparison:** pull one real listed option quote
   (with its date/time and source) and compare model vs market — then
   explain the gap (bid/ask, dividends, American exercise, vol smile)
   rather than tuning σ until it matches.
5. **Monte Carlo for a path-dependent payoff** (e.g. Asian or barrier):
   the closed form no longer exists, so Monte Carlo + tree is the check.

## Project 2 — pairs trading (outline only, not built yet)

- Pick a pair on statistics, not on the names sounding similar
  (the reel's examples: Coca-Cola / Pepsi, Nvidia / AMD).
- Test cointegration (not just correlation), define the spread and a
  z-score entry/exit rule, include transaction costs and slippage,
  and test out-of-sample. If it fails out-of-sample, record the kill —
  a failed test with a written reason is a better portfolio piece than
  a backtest that only works in-sample.

## What this is not

- Not financial advice, not a trading signal, and not a recommendation
  to trade options. No market data is fetched, no trade is placed.
- Not connected to the firm's asim-bench work or its COO — this is a
  separate learning/portfolio project.
