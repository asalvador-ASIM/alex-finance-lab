# Quality-at-a-Discount Screener

Implements Alex's 2026-12-08 framework gates in code. Missing data fails
closed: an unknown value never passes a gate.

![Gate funnel on synthetic example input](../docs/assets/screener-hero.png)

## Rules

A name passes only if it clears **all five quality gates** and **at least
two of the four discount tests**.

| Quality gate | Threshold |
|---|---|
| 5-year ROIC | > 15% (prefer > 20%) |
| Gross margin | > 30% |
| FCF conversion | > 0.8 |
| Net debt / EBITDA | < 2.5 |
| Interest coverage | > 6x |

| Discount test | Threshold |
|---|---|
| Earnings yield | > 8% |
| FCF yield | > 6% |
| P/E | < 15, or < 0.7x its own median |
| Distance from 52-week high | ≥ 30% below |

## Run it

```bash
python3 screener.py --test                           # 3 self-tests
python3 screener.py examples/sample_synthetic.csv    # demo input
python3 screener.py your_input.csv
```

Input columns:
`ticker,roic5y,gm,fcf_conv,nd_ebitda,coverage,ey,fcf_yield,pe,pe_median,pct_below_high`
(percentages as numbers, e.g. `21` for 21%).

`examples/sample_synthetic.csv` holds **16 made-up tickers (SYN01–SYN16)**
with invented values chosen to exercise each gate, including blanks that
must fail. They are not real companies and the output is not a result.

## Status

v1 code. Framework applied manually in Dec 2026 (paper only). No
fundamentals data source, no backtest, no performance claim.
Paper/research only, not advice.
