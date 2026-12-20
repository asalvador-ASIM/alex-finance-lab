#!/usr/bin/env python3
"""One-command reproducible run of the whole lab, offline.

    python3 run_all.py            # self-tests + every analysis + charts
    python3 run_all.py --tests    # self-tests only

Runs every step with LAB_OFFLINE=1, so the cached price data in the repo
is the only input: nothing is downloaded and no cache file is rewritten.
Exits non-zero if any step fails or if the number of passing self-tests is
not EXPECTED_SELF_TESTS (the count shown on the README's CI badge).
"""
import argparse
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
EXPECTED_SELF_TESTS = 20
SELF_TEST_LINE = re.compile(r"All (\d+) self-tests pass")

TESTS = [
    ("options pricer self-tests", "options-pricer-project/options_pricer.py", ["--test"]),
    ("pairs trading self-tests", "pairs-trading-project/pairs_trading.py", ["--test"]),
    ("markowitz self-tests", "markowitz-project/markowitz.py", ["--test"]),
    ("quality screener self-tests", "quality-screener/screener.py", ["--test"]),
]
ANALYSES = [
    ("options pricer demo", "options-pricer-project/options_pricer.py", []),
    ("pairs: KO / PEP", "pairs-trading-project/pairs_trading.py", ["--pair", "KO", "PEP"]),
    ("pairs: NVDA / AMD", "pairs-trading-project/pairs_trading.py", ["--pair", "NVDA", "AMD"]),
    ("pairs: 10-pair cointegration screen", "pairs-trading-project/screen_pairs.py", []),
    ("markowitz full run", "markowitz-project/markowitz.py", []),
    ("screener on synthetic sample", "quality-screener/screener.py",
     ["quality-screener/examples/sample_synthetic.csv"]),
    ("README charts", "scripts/make_charts.py", []),
]


def run_step(label, script, args):
    print(f"\n{'=' * 72}\n>>> {label}: python {script} {' '.join(args)}\n"
          f"{'=' * 72}", flush=True)
    env = dict(os.environ, LAB_OFFLINE="1", MPLBACKEND="Agg")
    t0 = time.time()
    proc = subprocess.run([sys.executable, os.path.join(ROOT, script), *args],
                          cwd=ROOT, env=env, capture_output=True, text=True)
    sys.stdout.write(proc.stdout)
    sys.stdout.write(proc.stderr)
    rc = proc.returncode
    print(f"<<< {label}: {'ok' if rc == 0 else f'FAILED (exit {rc})'} "
          f"in {time.time() - t0:.1f}s", flush=True)
    passed = sum(int(n) for n in SELF_TEST_LINE.findall(proc.stdout))
    return rc == 0, passed if rc == 0 else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tests", action="store_true", help="self-tests only")
    steps = TESTS if ap.parse_args().tests else TESTS + ANALYSES
    print(f"Python {sys.version.split()[0]} on {sys.platform}")
    results = [(label, *run_step(label, script, args))
               for label, script, args in steps]
    print(f"\n{'=' * 72}\nSUMMARY")
    for label, ok, _ in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")
    failed = sum(not ok for _, ok, _ in results)
    tests_passed = sum(n for _, _, n in results)
    print(f"{len(results) - failed}/{len(results)} steps passed.")
    print(f"Self-tests: {tests_passed}/{EXPECTED_SELF_TESTS} passed.")
    return 1 if failed or tests_passed != EXPECTED_SELF_TESTS else 0


if __name__ == "__main__":
    sys.exit(main())
