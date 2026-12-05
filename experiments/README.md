# Experiments: alternatives study

Code here is not run by the grader. It reuses the parser and matcher from `src/cover.py`
unchanged (see `common.py`), so every method covers the same subject tree with the same
pattern matches; only the covering step differs.

Run everything from the repository root with Python 3.10+ (standard library only so far).

| File | What it does |
|---|---|
| `common.py` | Loads a tree (parse + match, no DP), scores a cover (area, root arrival), generates random subject trees |
| `greedy.py` | Alternative 1: greedy cover, largest matching pattern first |
| `compare_greedy.py` | Greedy vs. the DP of `run.py map` on all test trees and random trees of 10 to 2000 nodes |

## Alternative 1: greedy cover (largest pattern first)

Top-down from the root, each node that needs a cover takes the matching pattern that
covers the most subject nodes (ties: smaller area, smaller delay, then name), and the
pattern's node inputs are covered the same way. There is one pass and no cost tables.

```bash
python experiments/greedy.py tests/cover/visible/late.txt     # one tree, in run.py's output format plus DELAY
python experiments/compare_greedy.py                          # full comparison (about 2 s)
python experiments/compare_greedy.py --quick                  # fewer sizes and seeds
```

`compare_greedy.py` writes the random trees to `experiments/trees/` (`rand_<nodes>_s<seed>.txt`,
reproducible from the seed), writes per-tree results to `experiments/results/greedy_vs_dp.csv`,
and prints Markdown tables for the slides. It warns if greedy ever finds a smaller area than
the DP, which would mean the DP is not optimal.
