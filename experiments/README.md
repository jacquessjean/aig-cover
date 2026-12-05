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
| `slack_dp.py` | Delay mode with a two-pass slack-budgeted DP: forward min-delay DP, then area recovery in reverse topological order under a target delay |
| `compare_slack_dp.py` | Slack DP against DP only (same trees as experiment 1): same cover?, area, delay, run time |
| `pareto.py` | Pareto fronts of (area, arrival) per node; area mode or delay mode |
| `experiment1.py` | Experiment 1: greedy vs. DP vs. Pareto in both modes, on all test trees and random trees of 10 to 2000 nodes |
| `plot_exp1.py` | Plots of experiment 1 (quality and run time against tree size), from its CSV files |
| `abc_compare.py` | Experiment 2: our DP against ABC's mappers on the same trees and the same 9 cells |
| `abc/lib9.genlib` | The 9 cells as an ABC genlib library (same areas and delays, fanout delay 0) |
| `plot_abc.py` | Plots of experiment 2, from `results/abc_compare.csv` |
| `abc_showcase.py`, `showcase/` | Worked examples for experiment 2: tiny trees, one mechanism each, our cover next to ABC's gates (`results/abc_showcase.md`) |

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

**Slack DP, delay mode (`slack_dp.map_slack_budgeted_dp`).** Stage 1 is a forward
min-delay DP (earliest arrival per node, fastest match kept). The target delay is the
minimum root arrival, or a given `target_delay` if larger. Stages 2 and 3 walk every node in
reverse topological order with a required time (inf except at the root): each node takes
the smallest-area match (cell area plus the inputs' minimum subtree areas, the area-mode DP's
metric) whose earliest arrival meets its required time, then tightens its inputs' required
times. Stage 4 rebuilds the cover and checks its delay against the target. In a tree, nodes
inside a pattern keep an infinite required time and change nothing, so at the minimum delay
this makes the same choices as `dp_delay.py`: same cover on all 128 trees of experiment 1,
at about 1.8 times DP's run time because it visits every node, not only the cover's. This is
not because the library has no area/delay trade-offs (it has: INV over NOR2 is area 5, delay
3, and NAND2 over two INVs is area 7, delay 2; the root's Pareto front has more than one
point on 115 of 168 trees). It is because the method's extra machinery (required times
merged over several fanouts) only matters in a DAG, and every subject graph here is a tree.
`compare_slack_dp.py` compares it with DP alone and writes
`experiments/results/slack_vs_dp.csv` and `slack_vs_dp.png`; it is kept out of
experiment 1. Its own use is
a looser `target_delay`, which trades delay for area (on `late.txt`: target 8 gives area 14,
target 9 gives 11, the area-mode cover).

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
python experiments/slack_dp.py FILE [TARGET_DELAY]
python experiments/compare_slack_dp.py       # slack DP vs. DP (about 3 s)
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

## Experiment 2: our DP vs. ABC

[ABC](https://github.com/berkeley-abc/abc) (here `yosys-abc`, run under WSL/Linux) gets the
9 cells as `abc/lib9.genlib` and each subject tree as BLIF (one `.names` per AND2/INV). The
trees are experiment 1's fixed trees and its random and trap trees with all arrivals 0
(same generators, seeds and file names), plus read-once trees (`common.clean_tree`, files
`clean_<nodes>_s<seed>.txt`): every leaf is a new primary input and no INV sits on an INV,
so there is no `x · !x`, no constant, no repeated subtree and no double inversion for ABC to
remove. Per tree, four flows:

| Flow | ABC commands | What it is |
|---|---|---|
| `abc_map_a` | `read_library; read_blif; strash; map -a` | area-only mapping on the tree's structure |
| `abc_amap` | `... strash; amap` | ABC's area-oriented mapper |
| `abc_map` | `... strash; map` | delay mapping with area recovery |
| `abc_dch_map` | `... strash; dch; map` | the same after structural choices (restructuring) |

`strash` first stops `map` from balancing the AIG (`map` alone strashes and balances).
Every ABC netlist is checked with `cec` against the input, and its area and delay are
recomputed from the netlist ABC writes. ABC's own `print_stats` area can be larger: `map`
without `-s` leaves gates that drive nothing, which `write_blif` drops.

**Baselines.** Area: the minimum tree-cover area. `run.py map` (dp_area) and Pareto
(`pareto.py map`) both reach it; the script checks this on every tree and stops if they
differ (Pareto only breaks ties toward the fastest minimum-area cover). Delay: `run.py
delay`, which is the Pareto DP.

**Limit.** This ABC build skips `.input_arrival` lines, so ABC always sees every input at 0.
Delay is compared only on trees with all arrivals 0 (126 of 133); the others on area only.

**Why ABC can beat the exact tree-covering minimum.** Our DP is optimal *for covering the
given tree with structural matches*. ABC is not restricted to that:

1. *Sharing.* `strash` merges identical AND nodes and treats inverters as edge attributes,
   so repeated subtrees and repeated `INV x` become one gate (a DAG). On `rand_10_s0` the
   two `INV i1` nodes become one inverter.
2. *Boolean matching with free polarity.* ABC matches cut functions in both phases. On
   `rand_10_s0` it builds `n0 = n4 · !n2` as `AOI21(i5·i7, i6, NAND3(...))`, making `!n4`
   directly; our structural AOI21 matches only where the INV nodes appear in the tree.
   Area 18 against our 28.
3. *Logic optimization (`dch`).* SAT sweeping proves redundancy: 35 of 133 trees compute a
   constant (27 of the 40 random trees, and `test_500_nodes`: area 0). The random generator
   draws leaves from 8 inputs, so `x · !x` appears often (`rand_10_s0` is constant 0); this
   is a property of the generator, not of the covering algorithm.

**Where our DP wins.** On small trees with no sharing ABC's mappers are heuristics and our
DP is exact: on trap trees of 20 to 40 nodes `map -a` uses 13-17% more area and `amap` up
to 5% more; on the fixed trees `late` (`map -a` 14 vs. 11), `test_match_2` (49 vs. 40),
`test_area_1` (37 vs. 32), `test_delay_2` (12 vs. 10). Once strash can merge subtrees (trap
trees from about 100 nodes, where copies share primary inputs) ABC pulls ahead.

**Read-once trees: matching alone.** Nothing to simplify (0 constants, 0 ANDs merged by
strash, and `dch; map` is no better than `map`), yet ABC uses 17-19% less area at every
size from 100 nodes (39 of 40 trees smaller) and `map` has 20-25% less delay (39 of 40
faster). The cause is polarity. On `clean_10_s0` the tree has
`n4 = AND( INV(AND(i7,i6)), AND(i5, AND(INV i4, i3)) )`; the cover must pay for three AND2
cells (area 4, delay 2 each), because AOI21 needs an INV above its third input and `n5` has
none. ABC builds `n4 = AOI21(i7, i6, NAND3(i5, !i4, i3))`: it reads `n5` as
`INV(INV(n5))` = `INV(NAND3)`. Area 18 against our 25. The known fix within tree covering
(Rudell; Keutzer's DAGON) is to put an INV-INV pair on every edge of the subject graph and
add a zero-area `INV(INV(x))` wire pattern, so the matcher can pick each signal's polarity.

**Delay.** On trap trees `strash; map` reaches exactly `run.py delay` at every size: both
are delay-optimal for the same structure. ABC is never slower (126 trees: faster on 80, the
same on 46); it is faster where polarity, sharing or redundancy change the structure.
`dch; map` is faster on 109.

```bash
python3 experiments/abc_compare.py            # in WSL/Linux, needs yosys-abc or abc (about 5 s)
python3 experiments/abc_compare.py --quick
python experiments/plot_abc.py                # needs matplotlib
```

Writes `results/abc_compare.csv` (per tree: our area and delay, each flow's area, delay and
cell counts, ANDs before and after strash, whether the function is constant),
`results/abc_area.png` and `results/abc_delay.png`; `results/abc_compare.md` holds the
printed tables.
