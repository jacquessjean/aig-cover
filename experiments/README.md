# Experiments: the alternatives study

This folder compares other ways of covering the same subject trees with what `run.py`
does. It is **not run by the grader**. `run.py` and `src/` do not depend on anything here.

Every method here reuses the parser and matcher from `src/cover.py` unchanged (through
[common.py](common.py)). So every method covers the same tree with the same pattern
matches, and only the covering step differs. Every cover any script produces is checked
to be legal before it is printed or counted.

---

## Setup

| Need | Used by | Install |
|---|---|---|
| Python 3.10+ | everything | the same Python as `run.py` |
| [matplotlib](https://matplotlib.org) | the scripts that draw PNG plots (`plot_exp1.py`, `plot_abc.py`, `compare_slack_dp.py`, `report_items.py`) | `python -m pip install matplotlib` |
| ABC (`yosys-abc` or `abc` on `PATH`) | Experiment 2 only (`abc_compare.py`, `abc_showcase.py`) | Linux or WSL: `sudo apt install yosys`, which provides `yosys-abc` |

The other scripts use only the standard library.

**Run every command from the repository root**, the folder above this one, as
`python experiments/<script>.py`. The scripts find their own files, so they also work from
other folders, but every example here assumes the root.
On macOS/Linux type `python3` instead of `python`.

---

## Quick start: one command for any method

[experiments.py](experiments.py) runs greedy, DP or Pareto in area or delay mode on one tree.
It can also save the output file and draw the cover.

```bash
python experiments/experiments.py tests/cover/visible/late.txt -a all -m both -q
```

Expected output (the run times will differ):

```
late: 10 nodes, 3 inputs (parse + match 0.31 ms)

[greedy / area]  AREA 14  DELAY 8  cells 5  0.11 ms

[greedy / delay]  AREA 14  DELAY 8  cells 5  0.02 ms

[dp / area]  AREA 11  DELAY 9  cells 2  0.05 ms

[dp / delay]  AREA 14  DELAY 8  cells 5  0.04 ms

[pareto / area]  AREA 11  DELAY 9  cells 2  0.23 ms

[pareto / delay]  AREA 14  DELAY 8  cells 5  0.05 ms
```

### Options

```
python experiments/experiments.py FILE [-a ALGO ...] [-m MODE ...] [-o [OUT]] [-d [SVG]] [-q]
```

| Option | Values | Default | Meaning |
|---|---|---|---|
| `FILE` | a subject tree | required | Same format as `run.py` uses |
| `-a`, `--algo` | `greedy` `dp` `pareto` `all` | `dp` | Method(s) to run. You can give several: `-a greedy pareto` |
| `-m`, `--mode` | `area` `delay` `both` | `area` | Mode(s) to run. You can give several. |
| `-o`, `--out` | nothing, or a path | off | Save the mapping file. With no path it goes to `experiments/results/out/<tree>_<algo>_<mode>.out`. |
| `-d`, `--draw` | nothing, or a path | off | Save an SVG drawing. With no path it goes to `figures/<tree>_<algo>_<mode>.svg`. |
| `-q`, `--quiet` | | off | Print one summary line per run instead of the whole cover |
| `-h`, `--help` | | | Show the help text |

If you give a path to `-o` or `-d` and also ask for more than one run, `_<algo>_<mode>` is added
to each file name, so no run overwrites another. For example,
`-a greedy dp -d out.svg` writes `out_greedy_area.svg` and `out_dp_area.svg`.

The mapping file has the same format as `run.py` output: area mode has no `DELAY` line,
and delay mode has one. You can pass it to `python run.py draw FILE MAPPING`.

### Which code each choice runs

| Mode | `greedy` | `dp` | `pareto` |
|---|---|---|---|
| `area` | `greedy.greedy_cover`: largest pattern first | `AIG.dp_area` in `src/cover.py`, the same as `run.py map` | `pareto.pareto_cover`: minimum area, then minimum arrival |
| `delay` | `greedy.fastest_cover`: fastest cover per node, no area recovery | `dp_delay.delay_dp_cover`: one value per node plus top-down area recovery | `pareto.pareto_cover`: the same method as `run.py delay` |

### More examples

```bash
# Pareto in delay mode, saving the output file and the drawing under the default names
python experiments/experiments.py tests/cover/visible/late.txt -a pareto -m delay -o -d

# Greedy against DP in area mode, with the output files saved under your own names
python experiments/experiments.py tests/my_tests/test_area_1.txt -a greedy dp -o area1.out

# Every method in delay mode on a large tree, summary lines only
python experiments/experiments.py tests/my_tests/test_500_nodes.txt -a all -m delay -q
```

---

## Running each experiment

Each row is a complete command. The scripts overwrite their own output files in
`results/` every time they run.

| I want to... | Command | Needs | Writes |
|---|---|---|---|
| Run experiment 1 (greedy vs. DP vs. Pareto) | `python experiments/experiment1.py` (about 3 s; add `--quick` for fewer sizes and seeds) | – | `trees/*.txt`, `results/exp1_area.csv`, `results/exp1_delay.csv`; prints Markdown tables |
| Plot experiment 1 | `python experiments/plot_exp1.py` (run `experiment1.py` first) | matplotlib | `results/exp1_{random,trap}_{area,delay,runtime}.png` |
| Compare slack DP with DP | `python experiments/compare_slack_dp.py` (about 3 s; add `--quick`) | matplotlib | `results/slack_vs_dp.csv`, `results/slack_vs_dp.png` |
| Make the handout's four report items | `python experiments/report_items.py` | matplotlib | `results/report_items.md`, `results/late_curve.png`, `results/runtime_report.png` |
| Hidden test cases: outputs, pictures, numbers vs. the reference and the true optimum | `python experiments/hidden_report.py` | none | `tests/hidden_results/README.md`, `tests/hidden_results/<case>_<mode>.out` and `.svg` |
| Run experiment 2 (our DP vs. ABC) | `python3 experiments/abc_compare.py` in Linux/WSL (about 5 s; add `--quick`) | ABC | `results/abc_compare.csv`; prints the tables kept in `results/abc_compare.md` |
| Plot experiment 2 | `python experiments/plot_abc.py` (run `abc_compare.py` first; works on Windows too) | matplotlib | `results/abc_area.png`, `results/abc_delay.png` |
| Make experiment 2's worked examples | `python3 experiments/abc_showcase.py` in Linux/WSL | ABC | `results/abc_showcase.md` |

**Order matters for the two plot scripts.** Run `experiment1.py` before `plot_exp1.py`, and
`abc_compare.py` before `plot_abc.py`. The CSVs in `results/` are committed, so the plot
scripts also work straight after a clone. The other scripts generate the trees they need
in `trees/`. This folder is in `.gitignore`, so a fresh clone doesn't have it.

**Running a single method directly.** Each method script also works on its own and prints
the `run.py` output format, with a `DELAY` line added:

```bash
python experiments/greedy.py [map|delay] FILE
python experiments/dp_delay.py FILE
python experiments/slack_dp.py FILE [TARGET_DELAY]
python experiments/pareto.py [map|delay] FILE
```

`experiments.py` above covers all of these except `slack_dp.py`, and it adds the legality
check, saving and drawing.

---

## Files

| File | What it does |
|---|---|
| `experiments.py` | One command for any method and mode, with saving and drawing (see [Quick start](#quick-start-one-command-for-any-method)) |
| `common.py` | Loads a tree (parse + match, no DP), checks that a cover is legal, scores a cover (area, root arrival), rebuilds a cover from a `dp_area`/`dp_delay` path, generates random, read-once and trap trees |
| `greedy.py` | Greedy covers: largest matching pattern first (area mode), fastest cover per node (delay mode) |
| `dp_delay.py` | Delay mode with a normal one-value-per-node DP plus top-down area recovery |
| `slack_dp.py` | Delay mode with a two-pass slack-budgeted DP: forward min-delay DP, then area recovery in reverse topological order under a target delay |
| `pareto.py` | Pareto fronts of (area, arrival) per node; area mode or delay mode |
| `experiment1.py` | Experiment 1: greedy vs. DP vs. Pareto in both modes, on all test trees and random trees of 10 to 2000 nodes |
| `plot_exp1.py` | Plots of experiment 1 (quality and run time against tree size), from its CSV files |
| `compare_slack_dp.py` | Slack DP against DP alone (same trees as experiment 1): same cover?, area, delay, run time |
| `report_items.py` | The handout's four report items: late.txt covers and their full area-delay curve (all covers enumerated), both AND2 input orders vs. one, run time of both modes and front sizes |
| `hidden_report.py` | Runs the hidden cases (`tests/cover/hidden`) in both modes as the grader does, diffs the graded mode with the reference output, enumerates every legal cover to check each mode against the true optimum, and draws every output |
| `abc_compare.py` | Experiment 2: our DP against ABC's mappers on the same trees and the same 9 cells |
| `abc/lib9.genlib` | The 9 cells as an ABC genlib library (same areas and delays, fanout delay 0) |
| `plot_abc.py` | Plots of experiment 2, from `results/abc_compare.csv` |
| `abc_showcase.py`, `showcase/` | Worked examples for experiment 2: tiny trees, one mechanism each, our cover next to ABC's gates |
| `results/` | Every CSV, PNG and Markdown table the scripts write |
| `trees/` | Generated trees, written by `experiment1.py` (not in git) |
| `sources/` | The papers the study is based on (PDF) |
| `deck/` | The scripts that built `slides.pptx` and `presentation.pptx` (Node.js with pptxgenjs and sharp) and exported the PDFs through PowerPoint (`export.ps1`, Windows only). `build.js` uses absolute paths on the author's machine, so it needs editing before it runs elsewhere. |