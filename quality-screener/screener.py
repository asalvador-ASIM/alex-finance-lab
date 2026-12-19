#!/usr/bin/env python3
"""Quality-at-a-discount screener v1 (2026-12-08 framework, code 2026-12-19).

Quality gates (all five must pass):
    ROIC 5y > 15% (prefer > 20%), gross margin > 30%, FCF conversion > 0.8,
    net debt / EBITDA < 2.5, interest coverage > 6x.
Discount tests (at least two of four must pass):
    earnings yield > 8%, FCF yield > 6%, P/E < 15 or < 0.7x its median,
    >= 30% below the 52-week high.

Missing data = FAIL (never pass on unknown). Educational, paper only,
not advice.

Input CSV columns:
    ticker,roic5y,gm,fcf_conv,nd_ebitda,coverage,ey,fcf_yield,pe,pe_median,pct_below_high

Usage:
    python3 screener.py --test
    python3 screener.py input.csv
"""
import csv
import sys

QUALITY_GATES = ("ROIC 5y > 15%", "Gross margin > 30%", "FCF conversion > 0.8",
                 "Net debt/EBITDA < 2.5", "Coverage > 6x")
DISCOUNT_TESTS = ("Earnings yield > 8%", "FCF yield > 6%",
                  "P/E < 15 or < 0.7x median", ">= 30% below 52wk high")
MIN_DISCOUNT_PASSES = 2


def num(v):
    """Parse a CSV cell to float; blank or non-numeric -> None."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def gate_checks(r):
    """Return (quality, discount): lists of booleans in the order of
    QUALITY_GATES and DISCOUNT_TESTS. A missing value fails its check."""
    def g(k):
        return num(r.get(k))

    def above(k, x):
        return g(k) is not None and g(k) > x

    def below(k, x):
        return g(k) is not None and g(k) < x

    pe, pe_med = g("pe"), g("pe_median")
    quality = [above("roic5y", 15), above("gm", 30), above("fcf_conv", 0.8),
               below("nd_ebitda", 2.5), above("coverage", 6)]
    discount = [above("ey", 8), above("fcf_yield", 6),
                (pe is not None and pe < 15)
                or (pe is not None and bool(pe_med) and pe < 0.7 * pe_med),
                g("pct_below_high") is not None and g("pct_below_high") >= 30]
    return quality, discount


def grade(r):
    """Return (quality_pass, discount_pass, quality_score, discount_score)."""
    q, d = gate_checks(r)
    return all(q), sum(d) >= MIN_DISCOUNT_PASSES, sum(q), sum(d)


def run_tests():
    good = dict(roic5y=21, gm=70, fcf_conv=.9, nd_ebitda=1, coverage=10,
                ey=9, fcf_yield=7, pe=20, pe_median=30, pct_below_high=10)
    assert grade(good)[:2] == (True, True)
    missing_roic = dict(good, roic5y="", pe=10, pct_below_high=40)
    assert grade(missing_roic)[0] is False
    expensive = dict(good, ey=2, fcf_yield=2, pe=30, pct_below_high=5)
    assert grade(expensive)[1] is False
    print("All 3 self-tests passed.")


def main(path):
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            q, d, qs, ds = grade(r)
            print(r["ticker"], "PASS" if q and d else "fail",
                  f"quality {qs}/5 discount {ds}/4")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
        sys.exit(0)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
