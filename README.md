# aig-covering: a tree-covering technology mapper

CSCE 3304 Digital Design II, Project 2 (Fall 2026), Option 5.

`run.py` reads a subject tree of AND2 and INV nodes and covers it with a library of nine
standard cells (INV, NAND2, AND2, NOR2, NAND3, AOI21, OAI21, XNOR2, XOR2). It does this in two modes:

- **Area mode** (`map`) finds the cover with the smallest total area.
- **Timing mode** (`delay`) finds the smallest root arrival time first, then the
  smallest area among the covers that reach it.

It can also draw any cover as an SVG. The full specification (cell areas and delays,
tie rules, output format) is in the handout,
[CSCE3304_Project_Option5_cover.md](CSCE3304_Project_Option5_cover.md).

---

## Quick start (2 minutes)

**You need:** Python 3.10 or later. `run.py` uses only the standard library, so there is
nothing to install.

**1. Open a terminal in the repository root**, the folder that contains `run.py`. Every
command in this file assumes you are there.

```bash
python --version          # must say 3.10 or later
```

> **Windows:** `python` works. **macOS/Linux:** use `python3` wherever this file says `python`.

**2. Map a tree for minimum area:**

```bash
python run.py map tests/cover/visible/late.txt
```

Expected output:

```
AREA 11
NOR2 n10
XNOR2 n07
```

**3. Map the same tree for minimum delay:**

```bash
python run.py delay tests/cover/visible/late.txt
```

Expected output:

```
DELAY 8
AREA 14
AOI21 n10
INV n01
INV n04
NAND2 n03
NAND2 n06
```

**4. Draw both covers:**

```bash
python run.py draw tests/cover/visible/late.txt map
python run.py draw tests/cover/visible/late.txt delay
```

This writes `figures/late_area.svg` and `figures/late_delay.svg`. Open them in any web browser.

If all four steps match, everything works.

---

## Commands

All commands print to standard output. Each takes one subject-tree file (format below).

| Command | What it does |
|---|---|
| `python run.py map FILE` | Area mode. Prints `AREA n`, then one `PATTERN node` line per cell, sorted. |
| `python run.py delay FILE` | Timing mode. Prints `DELAY d`, `AREA n`, then the cell lines, sorted. |
| `python run.py draw FILE MAPPING` | Draws the cover in `MAPPING` (a saved output of `map` or `delay`) and prints the SVG to standard output. This is the form the grader uses. |
| `python run.py draw FILE map` or `python run.py draw FILE delay` | Solves the tree and draws the result in one step. Writes `figures/<name>_area.svg` or `figures/<name>_delay.svg`. |

Each output line `PATTERN node` means that a cell of type `PATTERN` is placed with its output at
subject node `node`.

### Drawing a saved mapping

```bash
python run.py delay tests/cover/visible/late.txt > late.out
python run.py draw tests/cover/visible/late.txt late.out > late.svg
```

> **Windows PowerShell 5.1** (the blue "Windows PowerShell" window) saves `>` output as UTF-16, so
> browsers may not open the SVG. Use the one-step form (`draw FILE map`), which writes the file
> itself, or run the command in PowerShell 7, cmd.exe or Git Bash.

---

## Input format

```
# comments start with #
.inputs a b c              primary inputs (leaves; not nodes)
.arrival a 3               optional: input a arrives at time 3 (default 0); used by delay mode
.node n1 INV a             NAME INV CHILD
.node n2 AND2 n1 b         NAME AND2 CHILD1 CHILD2
.root n2                   exactly one root
```

The graph must be a **tree**: every node except the root has exactly one parent. A primary
input may feed several nodes. Example files are in
[tests/cover/visible/](tests/cover/visible/) and [tests/my_tests/](tests/my_tests/).

---

## How it works

All of the algorithm is in [src/cover.py](src/cover.py), in the class `AIG`:

1. **Parse** (`parse`) reads the file and orders the nodes so that children come before parents.
2. **Match** (`match_graph`) finds, at every node, every library pattern that lines up with the
   tree there. It tries both input orders of each AND2, and it requires an input that appears
   twice in a pattern (XOR2, XNOR2) to be the same signal both times.
3. **Area mode** (`dp_area`) is a dynamic program. Each node keeps its minimum-area cover, and
   ties are broken by the handout's signature rule.
4. **Timing mode** (`dp_delay`) is a dynamic program over Pareto fronts. Each node keeps every
   (area, arrival) pair that no other cover beats on both. The root takes its minimum arrival,
   then the minimum area at that arrival, then the smallest signature.

The drawing code is in [src/draw.py](src/draw.py).

---

## Checking that it works

**The course grader** runs the public cases and prints PASS or FAIL for each, plus a score:

```bash
python grade.py cover --sub .                # everything (expected: 7/7, 50.0 / 50)
python grade.py cover --sub . --only core    # the four core cases only
```

**The full test suite** runs the grader plus my own cases, edge cases, generated trees,
determinism, speed and draw checks. See [tests/README.md](tests/README.md).

```bash
python tests/run_all.py --fast     # skips the largest trees (about 2 minutes)
python tests/run_all.py            # everything
```

The suite tests **only the files git tracks**, so it can't pass because of a file that is
on your disk but not in the repository. Commit a new file before you rely on the result.

---

## Repository layout

| Path | Contents |
|---|---|
| `run.py` | The entry point the grader calls (`map`, `delay`, `draw`). |
| `src/cover.py` | Parser, matcher and both dynamic programs. |
| `src/draw.py` | SVG drawing of a cover. |
| `grade.py` | The course grader (public cases). Do not edit. |
| `tests/` | Public cases (`cover/`, `manifest.json`), my own trees (`my_tests/`) and the test suite. See [tests/README.md](tests/README.md). |
| `figures/` | SVGs written by `run.py draw FILE map\|delay`. |
| `experiments/` | The alternatives study: greedy, a one-value delay DP, slack DP, Pareto fronts and ABC. It is not run by the grader. See [experiments/README.md](experiments/README.md). |
| `slides.pdf`, `presentation.pdf` | The full slide deck and the 10-minute talk (`.pptx` sources next to them). |
| `AI_USE.md` | Record of AI tool use, as the course policy requires. |
| `CSCE3304_Project_Option5_cover.md` | The project handout. |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'src'` | You are not in the repository root. `cd` to the folder that contains `run.py`. |
| `python: command not found` (macOS/Linux) | Use `python3`. |
| `SyntaxError` or `TypeError` at start-up | Python is older than 3.10. Check `python --version`. |
| `usage: run.py <map\|delay\|draw> ...` | A command or file argument is missing. See [Commands](#commands). |
| The SVG is blank or won't open | See the PowerShell 5.1 note under [Drawing a saved mapping](#drawing-a-saved-mapping). |
| `FileNotFoundError` | Paths are relative to the current folder. Run from the repository root, or give a full path. |
