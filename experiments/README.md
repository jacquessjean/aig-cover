# Experiments: alternatives study

Code here is not run by the grader. It reuses the parser and matcher from `src/cover.py`
unchanged (see `common.py`), so every method covers the same subject tree with the same
pattern matches; only the covering step differs.

Run everything from the repository root with Python 3.10+ (standard library only so far).

| File | What it does |
|---|---|
| `common.py` | Loads a tree (parse + match, no DP), scores a cover (area, root arrival), rebuilds a cover from a `dp_area`/`dp_delay` path, generates random subject trees |
| `greedy.py` | Greedy covers: largest matching pattern first (area mode), fastest cover per node (delay mode) |
| `dp_delay.py` | Delay mode with a normal one-value-per-node DP plus top-down area recovery |
| `pareto.py` | Pareto fronts of (area, arrival) per node; area mode or delay mode |
| `experiment1.py` | Experiment 1: greedy vs. DP vs. Pareto in both modes, on all test trees and random trees of 10 to 2000 nodes |

## Experiment 1: greedy vs. DP vs. Pareto

| Mode | Greedy | DP (one value per node) | Pareto (front per node) |
|---|---|---|---|
| Area | `greedy.greedy_cover` | `dp_area` in `src/cover.py` (`run.py map`) | `pareto.py` (min area, then min arrival) |
| Delay | `greedy.fastest_cover` | `dp_delay.py` | `dp_delay` in `src/cover.py` (`run.py delay`) |

**Greedy, area mode (largest pattern first).** Top-down from the root, each node that
needs a cover takes the matching pattern that covers the most subject nodes (ties: smaller
area, smaller delay, then name). The pattern's node inputs are covered the same way. There
is one pass and no cost tables.

**Greedy, delay mode (fastest per node).** Bottom-up, each node keeps only its fastest
cover (ties: smaller area). The root arrival is the minimum, but there is no area recovery.

**DP, delay mode.** Bottom-up, each node keeps two numbers: its earliest arrival and its
smallest area. Then a top-down pass recovers area: the root's required time is its earliest
arrival. Each node takes the match with the smallest estimated area among those that meet
its required time, and that match's inputs get the required time minus the cell delay. The
delay is optimal. The area is a heuristic, because the estimate uses each input's
unconstrained minimum area.

**Pareto, area mode.** Each node keeps every (area, arrival) pair that no other cover beats
on both. At a match, for each arrival `d` in the input fronts, each input takes its
smallest-area point with arrival ≤ `d`. This makes at most one candidate per input front
point, not every combination. The root takes the minimum area, then the minimum arrival.
The area equals `dp_area`'s, but the delay can be smaller, because `dp_area` ignores delay
when it breaks ties.

```bash
python experiments/experiment1.py             # full comparison (about 2 s)
python experiments/experiment1.py --quick     # fewer sizes and seeds
python experiments/greedy.py [map|delay] FILE # one tree, in run.py's output format plus DELAY
python experiments/dp_delay.py FILE
python experiments/pareto.py [map|delay] FILE
```

`experiment1.py` writes the random trees to `experiments/trees/` (`rand_<nodes>_s<seed>.txt`,
and `..._arr.txt` with random input arrivals for delay mode, reproducible from the seed).
It writes per-tree results to `experiments/results/exp1_area.csv` and `exp1_delay.csv` and
prints Markdown tables for the slides. It prints a `WARNING` line if any of these fails:

- In area mode, DP and Pareto must reach the same area, and no greedy may beat it.
- In delay mode, all methods except largest-first must reach the same delay.
- In delay mode, no method may have less area than `run.py delay`.
- `run.py delay` must give the same result as `pareto.py delay`, which serves as an
  independent reference while `dp_delay` changes.
