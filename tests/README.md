# Tests

Run everything with one command from the repository root:

```
python tests/run_all.py            # all tests, on the files git tracks (as a fresh clone)
python tests/run_all.py --head     # the last commit instead, via git clone
python tests/run_all.py --fast     # skip the largest trees
python tests/run_all.py -k Draw    # only tests whose name contains "Draw"
```

## Layout

| Path | What it is |
|---|---|
| `manifest.json`, `cover/` | The course's public cases and expected outputs, read by `grade.py`. Do not edit. |
| `my_tests/` | My own input trees. |
| `golden/cases.json` | Expected results for every case the suite runs: the visible cases, `my_tests/`, edge cases and generated trees. |
| `run_all.py` | The single entry point. |
| `test_suite.py` | Runs `grade.py`; checks expected answers, cover legality, area/timing consistency, input format, determinism, `draw`, speed, and the program rules (standard library, Python 3.10). |
| `test_regressions.py` | One class per issue found in review: fresh clone, signature tie-break, XOR2/XNOR2 matching, inline comments. |
| `harness.py` | Shared helpers: the fresh-clone copy, running `run.py`, and an independent check that a printed cover is legal. |

## Notes

- Every test runs `run.py` in a temporary copy holding only the files git tracks, so
  an uncommitted or ignored file can't hide a failure. Commit new files before relying on the result.
- In `golden/cases.json`, `lines` is `null` where the handout's tie rule leaves more than one
  optimal cover (or the tree is too large to list them all). Those cases check AREA, DELAY,
  the signature and the cover's legality instead of exact lines.
