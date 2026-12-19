# Options Pricer

![Payoff vs model value and gamma surface](../docs/assets/options-hero.png)

A European options pricer with three independent methods that must agree:
Black-Scholes closed form, a Cox-Ross-Rubinstein binomial tree and Monte
Carlo with antithetic variates. Greeks and implied volatility included.
If the three prices disagree, something is wrong, so a bug shows up as a
disagreement instead of a plausible-looking number.

Project idea from Mariana Antaya's (@mar_antaya) "Financial Engineering:
Projects I wish I did sooner", part 1.

**Status:** starter built and verified 2026-12-01; demo numbers below reproduced
exactly on 2026-12-19. Self-tests 6/6.

## Run it

```bash
python3 options_pricer.py          # demo: one ATM option, all three methods
python3 options_pricer.py --test   # 6 self-tests
```

| File | Contents |
|---|---|
| `options_pricer.py` | Black-Scholes, binomial tree, Monte Carlo, Greeks, implied vol, self-tests |

## Results

Demo case: S = $100, K = $100, T = 0.5 yr, r = 5%, σ = 20%.

| | Black-Scholes | Binomial (500 steps) | Monte Carlo (SE) |
|---|---|---|---|
| Call | $6.8887 | $6.8859 | $6.9044 ($0.0220) |
| Put | $4.4197 | $4.4169 | $4.4279 ($0.0151) |

- Call Greeks: delta +0.5977, gamma 0.0274, vega $0.2736 per vol point,
  theta −$0.0222/day, rho +$0.2644 per rate point.
- Put-call parity holds to < 1e-8. Implied vol round-trips exactly
  (a price at 20% vol implies 20.0000%).

## Design notes

1. **Assumptions:** European exercise, constant r and σ, no dividends,
   lognormal underlying, no jumps, no fees. Theta is per calendar day.
2. **Why three methods:** the closed form is fast but only covers the
   textbook case. The tree extends to early exercise and Monte Carlo
   extends to path-dependent payoffs. Agreement between them is the
   validation.
3. **Greeks:** delta is the price move per $1 in the stock, gamma is how
   fast delta moves, vega is the move per vol point, theta is the daily
   decay and rho is the rate sensitivity.
4. **Known limits:** volatility is not constant (the smile), real returns
   have fat tails and American options can be exercised early. None of
   these are modelled in this version.

## Next steps

1. **Dividends:** add a continuous yield q and re-run the convergence check.
2. **American pricing:** early exercise in the tree; show the American put
   is worth more than the European one and explain why.
3. **Volatility smile:** back out implied vol across strikes for one expiry
   and plot it.
4. **One real quote:** compare the model with a dated, sourced listed option
   quote and explain the gap (bid/ask, dividends, exercise style, smile)
   instead of tuning σ until it matches.
5. **Path-dependent payoff:** price an Asian or barrier option with Monte
   Carlo and the tree.

Pairs trading, the second project from the same list, is in
[`../pairs-trading-project/`](../pairs-trading-project/).

## Scope

Pricing and learning tool only. No market data is fetched, no trade is
placed, and nothing here is financial advice.
