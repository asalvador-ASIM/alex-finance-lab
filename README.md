# alex-finance-lab
Alex Salvador — finance portfolio projects. Process over performance: pre-registered rules, out-of-sample discipline, kills recorded not tuned away. Educational/paper only, not financial advice. Firm research repo is separate and not in here.

## Projects
- `options-pricer-project/` — Black-Scholes + binomial + Monte Carlo (antithetic), Greeks, implied vol. Self-tests verified 2026-12-19: 6/6 pass.
- `pairs-trading-project/` — Engle-Granger cointegration, z-score backtest, cached Yahoo data (24 tickers, Dec 2026). Self-tests verified 2026-12-19: 4/4 pass. Historical P&L superseded (hedge-sizing correction pending rerun, see docs/RESULTS.md) — do not quote returns.
- `markowitz-project/` — mean-variance optimizer, cached data. Self-tests verified 2026-12-19: 6/6 pass.
- `quality-screener/` — quality-at-a-discount gates (ROIC, margins, FCF conversion, leverage, coverage + discount tests). Self-tests: see docs/TESTING.md.

## Honesty rules
Seen out-of-sample windows are development data. New performance claims need forward windows registered before they start. Summer 2027 sells process, not performance.
