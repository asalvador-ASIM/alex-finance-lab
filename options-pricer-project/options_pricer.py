"""
Options pricer — Project 1 from Mariana Antaya's
"Financial Engineering / Projects I wish I did sooner" (Part 1).

What this is
------------
A self-contained European options pricer in pure Python
(stdlib + numpy/scipy only for the normal CDF) with THREE
independent methods that must agree:

  1. Black-Scholes closed form
  2. Cox-Ross-Rubinstein binomial tree
  3. Monte Carlo simulation (antithetic variates, seeded)

If the three disagree, something is wrong — that convergence
check is the point of the project, and it is what you defend
in an interview.

Assumptions (state them out loud, don't hide them)
---------------------------------------------------
* European exercise only (no early exercise — no American pricing here).
* Constant risk-free rate r and constant volatility sigma.
* No dividends (q = 0). Add a dividend yield later as an extension.
* Lognormal underlying, no jumps, frictionless market, no taxes/fees.
* Theta is quoted per calendar day (annual theta / 365).

Run it
-------
    python3 options_pricer.py            # demo + convergence check
    python3 options_pricer.py --test     # self-tests (parity, Greeks, convergence)

No market data is fetched and no trade is placed. This is a
pricing / learning tool, not financial advice.
"""

import argparse
import math
import sys

import numpy as np
from scipy.stats import norm


# ---------------------------------------------------------------- Black-Scholes

def _d1_d2(S, K, T, r, sigma):
    """Black-Scholes d1, d2. All inputs in annualised units; T in years."""
    if S <= 0 or K <= 0 or T <= 0 or sigma <= 0:
        raise ValueError("S, K, T and sigma must all be > 0")
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return d1, d2


def black_scholes(S, K, T, r, sigma, option="call"):
    """European Black-Scholes price."""
    d1, d2 = _d1_d2(S, K, T, r, sigma)
    if option == "call":
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    if option == "put":
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
    raise ValueError("option must be 'call' or 'put'")


def greeks(S, K, T, r, sigma, option="call"):
    """Delta, gamma, vega, theta (per day), rho for a European option.

    Vega is per 1.00 (100 vol points) — divide by 100 for per-1%-point.
    Rho is per 1.00 (100 rate points) — divide by 100 for per-1%-point.
    """
    d1, d2 = _d1_d2(S, K, T, r, sigma)
    pdf_d1 = norm.pdf(d1)
    gamma = pdf_d1 / (S * sigma * math.sqrt(T))
    vega = S * pdf_d1 * math.sqrt(T)          # per 1.00 vol
    if option == "call":
        delta = norm.cdf(d1)
        theta = (-(S * pdf_d1 * sigma) / (2 * math.sqrt(T))
                 - r * K * math.exp(-r * T) * norm.cdf(d2)) / 365.0
        rho = K * T * math.exp(-r * T) * norm.cdf(d2)
    elif option == "put":
        delta = norm.cdf(d1) - 1.0
        theta = (-(S * pdf_d1 * sigma) / (2 * math.sqrt(T))
                 + r * K * math.exp(-r * T) * norm.cdf(-d2)) / 365.0
        rho = -K * T * math.exp(-r * T) * norm.cdf(-d2)
    else:
        raise ValueError("option must be 'call' or 'put'")
    return {"delta": delta, "gamma": gamma, "vega": vega,
            "theta_per_day": theta, "rho": rho}


# ---------------------------------------------------------------- Binomial tree

def binomial_price(S, K, T, r, sigma, n_steps=500, option="call"):
    """Cox-Ross-Rubinstein binomial tree, European exercise."""
    if n_steps < 1:
        raise ValueError("n_steps must be >= 1")
    dt = T / n_steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    p = (math.exp(r * dt) - d) / (u - d)
    disc = math.exp(-r * dt)
    # Terminal payoffs, then roll back one step at a time.
    prices = np.array([S * (u ** j) * (d ** (n_steps - j))
                       for j in range(n_steps + 1)])
    if option == "call":
        values = np.maximum(prices - K, 0.0)
    elif option == "put":
        values = np.maximum(K - prices, 0.0)
    else:
        raise ValueError("option must be 'call' or 'put'")
    for _ in range(n_steps):
        values = disc * (p * values[1:] + (1 - p) * values[:-1])
    return float(values[0])


# ---------------------------------------------------------------- Monte Carlo

def monte_carlo_price(S, K, T, r, sigma, n_sims=200_000, seed=42,
                      option="call"):
    """Monte Carlo price with antithetic variates.

    Returns (price, standard_error). Seeded, so re-runs reproduce.
    """
    rng = np.random.default_rng(seed)
    half = n_sims // 2
    z = rng.standard_normal(half)
    z = np.concatenate([z, -z])  # antithetic pairs
    drift = (r - 0.5 * sigma ** 2) * T
    diffusion = sigma * math.sqrt(T)
    terminal = S * np.exp(drift + diffusion * z)
    if option == "call":
        payoffs = np.maximum(terminal - K, 0.0)
    elif option == "put":
        payoffs = np.maximum(K - terminal, 0.0)
    else:
        raise ValueError("option must be 'call' or 'put'")
    discounted = np.exp(-r * T) * payoffs
    return float(discounted.mean()), float(discounted.std(ddof=1)
                                           / math.sqrt(len(discounted)))


# ---------------------------------------------------------------- Implied vol

def implied_vol(price, S, K, T, r, option="call", lo=1e-4, hi=5.0):
    """Implied volatility by bisection. Returns None if price is
    outside the no-arbitrage range for the given inputs."""
    if price < max(0.0, (S - K * math.exp(-r * T)) if option == "call"
                   else (K * math.exp(-r * T) - S)):
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if black_scholes(S, K, T, r, mid, option) > price:
            hi = mid
        else:
            lo = mid
        if hi - lo < 1e-6:
            return 0.5 * (lo + hi)
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------- Convergence

def convergence_check(S, K, T, r, sigma, option="call"):
    """Price the same option three ways and report the spread."""
    bs = black_scholes(S, K, T, r, sigma, option)
    binom = binomial_price(S, K, T, r, sigma, n_steps=500, option=option)
    mc, se = monte_carlo_price(S, K, T, r, sigma, option=option)
    return {
        "black_scholes": bs,
        "binomial_500": binom,
        "monte_carlo": mc,
        "mc_std_error": se,
        "binomial_vs_bs": binom - bs,
        "mc_vs_bs": mc - bs,
        "mc_within_2se_of_bs": abs(mc - bs) <= 2 * se,
    }


# ---------------------------------------------------------------- Self-tests

def run_tests():
    """Checks that must pass. Raises AssertionError on failure."""
    S, K, T, r, sigma = 100.0, 100.0, 1.0, 0.05, 0.20
    call = black_scholes(S, K, T, r, sigma, "call")
    put = black_scholes(S, K, T, r, sigma, "put")
    # 1. Known textbook values (Hull-style): call ~10.4506, put ~5.5735.
    assert abs(call - 10.4506) < 0.01, f"call {call}"
    assert abs(put - 5.5735) < 0.01, f"put {put}"
    # 2. Put-call parity: C - P = S - K*exp(-rT).
    assert abs((call - put) - (S - K * math.exp(-r * T))) < 1e-8
    # 3. Greeks sanity: 0 < call delta < 1, -1 < put delta < 0,
    #    gamma > 0, vega > 0 for both.
    for opt in ("call", "put"):
        g = greeks(S, K, T, r, sigma, opt)
        assert g["gamma"] > 0 and g["vega"] > 0, g
    assert 0 < greeks(S, K, T, r, sigma, "call")["delta"] < 1
    assert -1 < greeks(S, K, T, r, sigma, "put")["delta"] < 0
    # 4. Binomial converges to Black-Scholes as steps grow.
    for n in (50, 500):
        assert abs(binomial_price(S, K, T, r, sigma, n, "call") - call) < 0.05, n
    # 5. Monte Carlo lands within 2 standard errors of Black-Scholes.
    mc, se = monte_carlo_price(S, K, T, r, sigma, option="call")
    assert abs(mc - call) <= 2 * se, (mc, call, se)
    # 6. Implied vol round-trips: price at sigma=0.20 implies 0.20.
    assert abs(implied_vol(call, S, K, T, r, "call") - 0.20) < 1e-3
    print("All 6 self-tests passed.")
    return True


# ---------------------------------------------------------------- Demo

def demo():
    S, K, T, r, sigma = 100.0, 100.0, 0.5, 0.05, 0.20
    print(f"Underlying S=${S:.2f}  Strike K=${K:.2f}  T={T} yr  "
          f"r={r:.0%}  sigma={sigma:.0%}\n")
    for option in ("call", "put"):
        chk = convergence_check(S, K, T, r, sigma, option)
        g = greeks(S, K, T, r, sigma, option)
        print(f"{option.upper()}: Black-Scholes ${chk['black_scholes']:.4f} | "
              f"binomial(500) ${chk['binomial_500']:.4f} | "
              f"Monte Carlo ${chk['monte_carlo']:.4f} "
              f"(SE ${chk['mc_std_error']:.4f})")
        print(f"  delta {g['delta']:+.4f}  gamma {g['gamma']:.4f}  "
              f"vega ${g['vega'] / 100:.4f}/1pt  "
              f"theta ${g['theta_per_day']:+.4f}/day  "
              f"rho ${g['rho'] / 100:+.4f}/1pt")
        print(f"  MC within 2 SE of BS: {chk['mc_within_2se_of_bs']}")
    print("\nImplied-vol round-trip: pricing the call above at "
          f"sigma=20% implies "
          f"{implied_vol(black_scholes(S, K, T, r, sigma, 'call'), S, K, T, r, 'call'):.4%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="European options pricer")
    parser.add_argument("--test", action="store_true",
                        help="run self-tests instead of the demo")
    args = parser.parse_args()
    if args.test:
        sys.exit(0 if run_tests() else 1)
    demo()
