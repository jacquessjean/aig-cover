"""Run every test with one command.

    python tests/run_all.py            # everything, on the files git tracks (a fresh clone)
    python tests/run_all.py --head     # test the last commit instead, via git clone
    python tests/run_all.py --fast     # skip the largest trees
    python tests/run_all.py -k Draw    # only tests whose name contains "Draw"

Suites:
    test_suite.py         grader, expected answers (tests/golden/cases.json), cover legality,
                          input format, determinism, draw, speed, program rules
    test_regressions.py   regression tests for the issues found in review
"""
import argparse
import os
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--head", action="store_true", help="test the last commit (git clone) instead of the working tree")
    ap.add_argument("--fast", action="store_true", help="skip the largest trees")
    ap.add_argument("-k", action="append", default=[], help="only run tests whose name contains this")
    ap.add_argument("-q", action="store_true", help="less output")
    a = ap.parse_args()
    if a.head:
        os.environ["COVER_TEST_HEAD"] = "1"
    if a.fast:
        os.environ["COVER_TEST_FAST"] = "1"
    sys.path.insert(0, HERE)
    sys.dont_write_bytecode = True  # keep tests/ free of __pycache__

    loader = unittest.TestLoader()
    if a.k:
        loader.testNamePatterns = [f"*{k}*" for k in a.k]
    suite = loader.discover(HERE, pattern="test_*.py", top_level_dir=HERE)
    print(f"Testing {'the last commit (git clone)' if a.head else 'the files git tracks (fresh-clone copy)'}"
          f"{', fast mode' if a.fast else ''}\n")
    t = time.time()
    result = unittest.TextTestRunner(verbosity=1 if a.q else 2).run(suite)
    bad = len(result.failures) + len(result.errors)
    print(f"\n{'ALL TESTS PASSED' if result.wasSuccessful() else f'{bad} TEST(S) FAILED'}"
          f" ({result.testsRun} tests, {time.time() - t:.0f}s)")
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
