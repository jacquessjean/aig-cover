# Report: tree-covering technology mapping (Option 5)

Jacques Jean Elia · CSCE 3304 Digital Design II · Fall 2026

This file collects every number, plot and picture the handout lists under **Report**, my
run times, and what does not work yet. Everything is reproduced with:

    python run.py draw tests/cover/visible/late.txt map      # figures/late_area.svg
    python run.py draw tests/cover/visible/late.txt delay    # figures/late_delay.svg
    python run.py draw tests/cover/visible/aoi21.txt map     # figures/aoi21_area.svg
    python experiments/report_items.py                       # items 2-4, writes experiments/results/

The raw output of the last command is in [experiments/results/report_items.md](experiments/results/report_items.md).

---

## 1. late.txt: the area-mode and timing-mode covers

`late.txt` has three inputs: **c arrives at 4, e at 4, f at 2**.

| Mode | Command | Cells | Area | Root arrival |
|---|---|---|---|---|
| Area | `run.py map` | XNOR2 (n07), NOR2 (n10) | **11** | **9** |
| Timing | `run.py delay` | AOI21 (n10), NAND2 (n03), NAND2 (n06), INV (n01), INV (n04) | **14** | **8** |

| Area mode | Timing mode |
|---|---|
| ![late.txt, area mode](figures/late_area.svg) | ![late.txt, timing mode](figures/late_delay.svg) |

**Which inputs made the covers differ.** In the area cover the late input **c** (arrival 4)
goes through the XNOR2, which has delay 3, so n07 is ready at 4 + 3 = 7. The NOR2 at the
root then takes n07 and e: max(7, 4) + 2 = **9**.

The timing cover breaks the XOR into small, fast cells, so c passes through only one cell of
delay 1 before the root cell:

- INV n01 (f): 2 + 1 = 3
- NAND2 n03 (c, n01): max(4, 3) + 1 = 5
- INV n04 (c): 4 + 1 = 5
- NAND2 n06 (n04, f): max(5, 2) + 1 = 6
- AOI21 n10 (e, n03, n06): max(4, 5, 6) + 2 = **8**

One time unit costs 3 area (11 → 14).

So the late **c** decides the critical path, and **e** decides whether shortening it pays.
Changing the arrivals of late.txt and rerunning both modes:

| c, e, f arrive at | Area mode (area, delay) | Timing mode (area, delay) |
|---|---|---|
| 4, 4, 2 (late.txt) | 11, 9 | 14, 8 |
| 0, 4, 2 | 11, 7 | 14, 6 |
| 4, 6, 2 | 11, 9 | 14, 8 |
| 4, 7, 2 | 11, 9 | **11, 9** (same cover) |

The XOR path through c is the slowest whenever e arrives by 6, so the timing mode splits the
XNOR2 to gain one unit. Once e arrives at 7, the root waits for e (7 + 2 = 9) whatever covers
the XOR, so the faster, larger cover buys nothing and both modes pick area 11.

## 2. late.txt: minimum area for every reachable root arrival

All **25 legal covers** of `late.txt` were enumerated by brute force (20 distinct
(area, arrival) pairs). For each root arrival that some cover reaches, the minimum area is:

| Root arrival | Minimum area | Cover |
|---|---|---|
| 8 | 14 | timing mode (`run.py delay`) |
| 9 | 11 | area mode (`run.py map`) |
| 10 | 15 | |
| 11 | 15 | |
| 12 | 20 | |
| 13 | 25 | |

![late.txt area-delay curve](experiments/results/late_curve.png)

Grey dots are all 25 covers; the green line is the minimum area per arrival; the two covers
of item 1 are circled. Only arrivals 8 and 9 are on the Pareto front: every cover slower
than 9 is also larger. That front, {(14, 8), (11, 9)}, is exactly what `run.py delay` keeps
at the root.

## 3. Matching the AND2 inputs in only one order

AIG children are ordered, so a cell whose sub-pattern can sit on either side of an AND2 is
stored as two patterns (NAND3, AOI21, OAI21: two each; XOR2, XNOR2: four each). To measure
what that buys, `dp_area` (unchanged) was run with every cell cut to its **first** pattern
only.

**aoi21.txt** is `t4 = AND2(INV a, INV(AND2(b, c)))`:

| Patterns stored | Cover | Area |
|---|---|---|
| Both orders | AOI21 | **4** |
| One order only | NOR2 + AND2 | **7** |

![aoi21.txt, area mode](figures/aoi21_area.svg)

The matcher walks a pattern with a stack, so it reads each AND2's right child first. The
first AOI21 pattern, `[2, 1, 0, 1, 2, 0, 0]`, is `AND(INV(AND(b, c)), INV a)`: the
mirror image of aoi21.txt. A mirrored copy of the tree
(`AND2(INV(AND2(b, c)), INV a)`, written by `report_items.py`) gets AOI21 = 4 with
either setting. So the node t4 is where one order misses the best cover.

Over all 19 fixed trees, **9 get worse** with one order only:

| Tree | Both orders | One order |
|---|---|---|
| aoi21 | 4 | 7 |
| test_delay_1 | 4 | 8 |
| test_delay_2 | 10 | 13 |
| test_delay_3 | 23 | 26 |
| test_delay_bt | 10 | 11 |
| test_area_1 | 32 | 42 |
| test_area_2 | 50 | 66 |
| test_match_2 | 40 | 50 |
| test_500_nodes | 972 | 1017 |

## 4. Run time of both modes, and how timing mode grows

Covering step only (cost tables and backtracking; parse and match are shared and timed
separately below). Random trees (`experiments/common.random_tree`), input arrivals uniform in
[0, 6], best of 5 runs, mean of 3 seeds.

| Nodes | `run.py map` (ms) | `run.py delay` (ms) | delay / map | Mean points kept per node |
|---|---|---|---|---|
| 10 | 0.015 | 0.030 | 2.0 | 1.00 |
| 25 | 0.039 | 0.088 | 2.2 | 1.12 |
| 50 | 0.083 | 0.162 | 2.0 | 1.00 |
| 100 | 0.170 | 0.393 | 2.3 | 1.20 |
| 250 | 0.466 | 0.945 | 2.0 | 1.09 |
| 500 | 0.915 | 1.925 | 2.1 | 1.09 |
| 1000 | 1.894 | 4.063 | 2.1 | 1.10 |
| 2000 | 3.786 | 8.191 | 2.2 | 1.12 |

End to end on `tests/my_tests/test_500_nodes.txt` (500 nodes), including Python start-up:
**53 ms** for `map` and **52 ms** for `delay`. Parse and match take 6.7 ms of that.

![run time](experiments/results/runtime_report.png)

**How timing mode's work grows with the number of arrival times kept per node.** Each node
keeps a Pareto front of k (area, arrival) points. For a match with inputs whose fronts have
k₁ … k_j points:

- the candidate time budgets are the distinct arrivals in those fronts: at most Σkᵢ;
- for each budget, every input scans its front for the cheapest point that arrives in time:
  Σkᵢ per budget.

So one match costs O((Σkᵢ)²), and a node with m matching patterns costs O(m · k²). Area mode
is the special case k = 1. With k bounded, both modes are linear in the tree size, and the
measured ratio is about 2×.

In practice k stays small. On 1000-node trees, spreading the input arrivals wider does not
grow the fronts, so the time per node stays flat:

| Input arrivals in | Mean points per node | Max | µs per node |
|---|---|---|---|
| [0, 0] | 1.10 | 4 | 3.6 |
| [0, 2] | 1.10 | 4 | 3.8 |
| [0, 6] | 1.10 | 4 | 3.9 |
| [0, 12] | 1.11 | 4 | 4.1 |
| [0, 25] | 1.10 | 4 | 4.0 |
| [0, 50] | 1.10 | 4 | 3.8 |
| [0, 100] | 1.11 | 5 | 4.2 |
| [0, 200] | 1.11 | 5 | 4.1 |

A front can only grow with the number of distinct arrival times below a node that come with
a real area/delay trade-off. These random trees rarely have such trade-offs, so k stays
near 1; a tree built from many trade-offs would grow k, and the time with k².

---

## What does not work yet

- **Trees only.** The input must be a tree. A DAG would first have to be split at its
  fanout points, and logic shared between the parts would then be paid for twice.
- **Structural matching.** A pattern matches only where the AIG has exactly its AND2 and INV
  nodes, so an inverter always costs area. ABC, which matches Boolean functions in either
  polarity, gets 17–19% less area on read-once trees for this reason (Experiment 2 in
  [experiments/README.md](experiments/README.md)). Rudell's inverter pairs would address it;
  not implemented.
- **Fixed delays.** Each cell has one delay number; load and fanout do not change it.
- **ABC comparison without late inputs.** The ABC build I used ignores `.input_arrival`, so
  trees with input arrivals are compared with ABC on area only.

Results: `grade.py cover` 50/50 (core, full and draw); `tests/run_all.py` 33/33.
