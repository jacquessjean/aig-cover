# Experiments: alternatives study

Code here is not run by the grader. It reuses the parser and matcher from `src/cover.py`
unchanged (see `common.py`), so every method covers the same subject tree with the same
pattern matches; only the covering step differs.

Run everything from the repository root with Python 3.10+. Everything is standard library
except `plot_exp1.py`, which uses [matplotlib](https://matplotlib.org).

| File | What it does |
|---|---|
| `common.py` | Loads a tree (parse + match, no DP), checks that a cover is legal, scores a cover (area, root arrival), rebuilds a cover from a `dp_area`/`dp_delay` path, generates random subject trees and trap trees |
| `greedy.py` | Greedy covers: largest matching pattern first (area mode), fastest cover per node (delay mode) |
| `dp_delay.py` | Delay mode with a normal one-value-per-node DP plus top-down area recovery |
| `pareto.py` | Pareto fronts of (area, arrival) per node; area mode or delay mode |
| `experiment1.py` | Experiment 1: greedy vs. DP vs. Pareto in both modes, on all test trees and random trees of 10 to 2000 nodes |
| `plot_exp1.py` | Plots of experiment 1 (quality and run time against tree size), from its CSV files |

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

**Where DP loses: trap trees.** The estimate is wrong when an input's smallest cover is too
slow for the required time that input gets. The motif `common._trap` (18 nodes, from
`tests/my_tests/test_match_2.txt`) is

    AND2( XOR2(a,b),  INV(AND2( INV(AND2(INV c, INV d)),  INV(AND2(AND2(f,g), h)) )) )

At its root the DP weighs AND2 over XOR2 and NAND2 against AOI21 over XNOR2 and NAND3. Its
estimates favour the AND2 side, but under the AND2 the c/d branch must arrive one level
earlier, so it cannot use its smallest cover (INV over NOR2, area 5, delay 3) and pays for
NAND2 over two INVs (area 7, delay 2). The AOI21 side leaves the small cover legal. One copy:
DP area 26, exact minimum 21, both at delay 5. `common.trap_tree` joins copies on primary
inputs with a balanced tree of INV(AND2) nodes, so every copy is on a critical path: DP then
uses 17-24% more area than Pareto at every size, more than greedy (about 9%). With random input
arrivals most copies get slack and the gap falls to about 4%, and on the random trees it is
almost always 0. The mistake needs tight timing.

**Pareto, area mode.** Each node keeps every (area, arrival) pair that no other cover beats
on both. At a match, for each arrival `d` in the input fronts, each input takes its
smallest-area point with arrival ≤ `d`. This makes at most one candidate per input front
point, not every combination. The root takes the minimum area, then the minimum arrival.
The area equals `dp_area`'s, but the delay can be smaller, because `dp_area` ignores delay
when it breaks ties.

```bash
python experiments/experiment1.py             # full comparison (about 3 s)
python experiments/experiment1.py --quick     # fewer sizes and seeds
python experiments/plot_exp1.py               # plots, after experiment1.py
python experiments/greedy.py [map|delay] FILE # one tree, in run.py's output format plus DELAY
python experiments/dp_delay.py FILE
python experiments/pareto.py [map|delay] FILE
```

`experiment1.py` writes the generated trees to `experiments/trees/`, reproducible from the
seed: random trees `rand_<nodes>_s<seed>.txt` (and `..._arr.txt` with random input arrivals,
for delay mode), and trap trees `trap_<nodes>_s<seed>.txt` (all arrivals 0) and
`..._arr.txt` (delay mode only). It writes per-tree results to
`experiments/results/exp1_area.csv` and `exp1_delay.csv` and prints Markdown tables for the
slides.

Every gap is a percentage over the best result for that measure, never over greedy:

| Measure | Formula | Baseline |
|---|---|---|
| Area mode, area | `100 * (area - min area) / min area` | the minimum area, which DP and Pareto both reach |
| Area mode, delay | `100 * (arrival - Pareto arrival) / Pareto arrival` | Pareto's cover, the fastest of minimum area (DP has the same area, greedy more) |
| Delay mode, area | `100 * (area - Pareto area) / Pareto area` | Pareto (`run.py delay`): the exact minimum area at the minimum delay, which all three reach |

`plot_exp1.py` writes six PNGs to `experiments/results/`, each with two graphs, area mode
on the left and delay mode on the right, and each panel naming its baseline:

| PNG | Left: area mode | Right: delay mode |
|---|---|---|
| `exp1_random_area.png`, `exp1_trap_area.png` | % more area than the minimum | % more area than Pareto |
| `exp1_random_delay.png`, `exp1_trap_delay.png` | % later root arrival than Pareto | % later root arrival than the minimum (0 for all three) |
| `exp1_random_runtime.png`, `exp1_trap_runtime.png` | covering time, log-log | covering time, log-log |

Times are the best of 5 runs of the covering step alone (cost tables plus backtracking);
parsing and matching are shared by all methods and not timed.

Before any comparison, every cover is checked to be legal (`common.check_cover`: every
subject node covered by exactly one pattern, each pattern a real match at its node), and
the `AREA`/`DELAY` that `run.py` prints must be those of the cover it prints. Either
failure stops the run with an `ERROR` line. After the run it prints a `WARNING` line if
any of these fails:

- In area mode, DP and Pareto must reach the same area, and no greedy may beat it.
- In delay mode, all methods except largest-first must reach the same delay.
- In delay mode, no method may have less area than `run.py delay`.
- `run.py delay` must give the same result as `pareto.py delay`, which serves as an
  independent reference while `dp_delay` changes.
