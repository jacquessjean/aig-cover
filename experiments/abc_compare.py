"""Experiment 2: our tree-covering DP against ABC's standard-cell mappers.

ABC (https://github.com/berkeley-abc/abc) gets the same 9 cells as a genlib library
(experiments/abc/lib9.genlib: same areas, same delays, fanout delay 0) and each subject tree
as a BLIF file (one .names per AND2/INV node). Per tree, one ABC run tries these flows:

    abc_map_a    strash; map -a        area-only mapping on the tree's own structure
    abc_amap     strash; amap          ABC's area-oriented mapper
    abc_map      strash; map           delay mapping plus area recovery
    abc_dch_map  strash; dch; map      same, after structural choices (ABC may restructure)

`strash` before `map` keeps ABC from balancing the AIG (`map` alone strashes *and*
balances). Strashing still merges identical AND nodes, so if two branches of a tree compute
the same function ABC can share them (a DAG); tree covering cannot. The `and` column is the
AND count after strash, next to the tree's AND2 count.

Every ABC result is checked with `cec` against the input BLIF, and its area and delay are
recomputed here from the mapped netlist ABC writes (unit delays, all inputs at 0), not
taken from ABC's own report.

Limit: this ABC build skips `.input_arrival` lines in BLIF, so ABC always maps with every
input arriving at 0. Delay comparisons therefore use only trees whose arrivals are all 0;
trees with arrivals are compared on area only.

Ours: run.py map (dp_area) and run.py delay (dp_delay, the Pareto DP).

    python3 experiments/abc_compare.py           # same trees as experiment 1
    python3 experiments/abc_compare.py --quick   # fewer sizes and seeds

Needs `yosys-abc` (or `abc`) on PATH. Writes experiments/results/abc_compare.csv and
prints Markdown tables. Plot: experiments/plot_abc.py (needs matplotlib).
"""
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from common import (REPO, check_cover, clean_tree, cover_from_path, evaluate, load,
                    random_tree, trap_tree)
from experiment1 import RESULTS, TREES, table, write_csv
from pareto import pareto_cover, pareto_fronts

HERE = Path(__file__).resolve().parent
LIB = HERE / "abc" / "lib9.genlib"
FLOWS = [  # (name, ABC commands after read_blif)
    ("abc_map_a", "strash; map -a"),
    ("abc_amap", "strash; amap"),
    ("abc_map", "strash; map"),
    ("abc_dch_map", "strash; dch; map"),
]
AREA = {"INV": 2, "NAND2": 3, "AND2": 4, "NOR2": 3, "NAND3": 4, "AOI21": 4, "OAI21": 4,
        "XNOR2": 8, "XOR2": 8, "BUF": 1000, "ZERO": 0, "ONE": 0}
DELAY = {"INV": 1, "NAND2": 1, "AND2": 2, "NOR2": 2, "NAND3": 2, "AOI21": 2, "OAI21": 2,
         "XNOR2": 3, "XOR2": 3, "BUF": 1, "ZERO": 0, "ONE": 0}
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def abc_binary():
    for name in ("yosys-abc", "abc", "berkeley-abc"):
        if shutil.which(name):
            return name
    raise SystemExit("ERROR: no ABC binary (yosys-abc, abc) on PATH")


def to_blif(aig, path):
    """The subject tree as BLIF: AND2 -> `11 1`, INV -> `0 1`; the root is the output."""
    lines = [f".model {Path(aig.fileName).stem.replace('-', '_')}",
             ".inputs " + " ".join(aig.inputs), f".outputs {aig.root}"]
    for node in aig.nodes:
        kids = aig.graph[node]
        if len(kids) == 2:
            lines += [f".names {kids[0]} {kids[1]} {node}", "11 1"]
        else:
            lines += [f".names {kids[0]} {node}", "0 1"]
    lines.append(".end")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def score_mapped(blif_text, inputs, arrivals=None):
    """(area, delay, cells) of a mapped BLIF netlist from ABC. Inputs arrive at 0 unless
    arrivals ({input: time}) says otherwise."""
    gates = []  # (cell, input nets, output net), in file order
    for line in blif_text.splitlines():
        if line.startswith(".gate"):
            parts = line.split()
            pins = dict(p.split("=", 1) for p in parts[2:])
            out = pins.pop("O")
            gates.append((parts[1], list(pins.values()), out))
        elif line.startswith(".names"):  # a plain wire/constant ABC may leave at an output
            raise ValueError(f"unmapped logic in ABC output: {line}")
    arrival = {i: (arrivals or {}).get(i, 0) for i in inputs}
    pending = gates
    while pending:  # ABC writes gates in topological order, but don't rely on it
        later = []
        for cell, ins, out in pending:
            if all(i in arrival for i in ins):
                arrival[out] = DELAY[cell] + max((arrival[i] for i in ins), default=0)
            else:
                later.append((cell, ins, out))
        if len(later) == len(pending):
            raise ValueError("mapped netlist has a loop or an undriven net")
        pending = later
    outs = re.search(r"^\.outputs\s+(.*)$", blif_text, re.M).group(1).split()
    cells = {}
    for cell, _, _ in gates:
        cells[cell] = cells.get(cell, 0) + 1
    return sum(AREA[c] for c, _, _ in gates), max(arrival[o] for o in outs), cells


def run_abc(abc, blif, work):
    """{flow: (area, delay, cells, abc_area, abc_delay)}, ANDs after strash, ABC wall time."""
    cmds = [f"read_library {LIB}", f"read_blif {blif}", "strash", "print_stats"]
    for name, flow in FLOWS:
        cmds += [f"read_blif {blif}", flow, "print_stats", f"write_blif {work / name}.blif",
                 f"cec {blif}"]
    t0 = time.perf_counter()
    res = subprocess.run([abc, "-c", "; ".join(cmds)], capture_output=True, text=True)
    wall = time.perf_counter() - t0
    out = ANSI.sub("", res.stdout + res.stderr)
    if res.returncode:
        raise SystemExit(f"ERROR abc on {blif}:\n{out}")
    stats = [l for l in out.splitlines() if "i/o =" in l]
    verdicts = re.findall(r"Networks are (equivalent|NOT EQUIVALENT)", out)
    if len(stats) != 1 + len(FLOWS) or len(verdicts) != len(FLOWS):
        raise SystemExit(f"ERROR abc on {blif}: unexpected output\n{out}")
    ands = int(re.search(r"and =\s*(\d+)", stats[0]).group(1))
    results = {}
    for (name, _), line, verdict in zip(FLOWS, stats[1:], verdicts):
        if verdict != "equivalent":
            raise SystemExit(f"ERROR {name} on {blif}: ABC's mapped netlist is not equivalent")
        abc_area = float(re.search(r"area\s*=\s*([\d.]+)", line).group(1))
        # A constant output (dch can prove one) is one ZERO/ONE cell; ABC prints its
        # delay as -1000000000. Its delay here is 0.
        abc_delay = max(0.0, float(re.search(r"delay\s*=\s*(-?[\d.]+)", line).group(1)))
        # BLIF continues long lines (many inputs) with a trailing backslash.
        text = re.sub(r"\\\n", " ", (work / f"{name}.blif").read_text())
        inputs = re.search(r"^\.inputs\s+(.*)$", text, re.M).group(1).split()
        area, delay, cells = score_mapped(text, inputs)
        # `map` without -s leaves gates that drive nothing: print_stats counts them,
        # write_blif drops them, so the netlist can be smaller than ABC's report.
        if area > abc_area or delay != abc_delay:
            print(f"WARNING {name} on {blif}: ABC reports area {abc_area} delay {abc_delay}, "
                  f"its netlist has area {area} delay {delay}")
        results[name] = (area, delay, cells)
    return results, ands, wall


def ours(aig):
    area, path = aig.dp_area()
    cover = cover_from_path(aig, path)
    check_cover(aig, cover)
    a_area, a_delay = evaluate(aig, cover)
    assert a_area == area
    d_area, d_path, d_delay = aig.dp_delay()
    cover = cover_from_path(aig, d_path)
    check_cover(aig, cover)
    assert evaluate(aig, cover) == (d_area, d_delay)
    # Pareto in area mode reaches the same minimum area (checked here on every tree);
    # it only breaks ties toward the fastest such cover. run.py delay is the Pareto DP.
    p_cover = pareto_cover(aig, "map", pareto_fronts(aig))
    check_cover(aig, p_cover)
    p_area, p_delay = evaluate(aig, p_cover)
    if p_area != a_area:
        raise SystemExit(f"ERROR {aig.fileName}: run.py map area {a_area} != Pareto {p_area}")
    return a_area, a_delay, p_delay, d_area, d_delay


def pct(x, base):
    return round(100 * (x - base) / base, 1) if base else 0.0


def run(abc, path, family, work):
    aig, _ = load(path)
    blif = work / "in.blif"
    to_blif(aig, blif)
    abc_res, ands, wall = run_abc(abc, blif, work)
    a_area, a_delay, p_delay, d_area, d_delay = ours(aig)
    zero = all(v == 0 for v in aig.arrival_times.values())
    row = {
        "case": Path(path).stem, "family": family, "nodes": len(aig.nodes),
        "tree_and2": sum(1 for n in aig.nodes if len(aig.graph[n]) == 2),
        "abc_and_after_strash": ands, "arrivals_zero": int(zero),
        "dp_area": a_area, "dp_area_delay": a_delay, "pareto_area_delay": p_delay,
        "dp_delay": d_delay if zero else "", "dp_delay_area": d_area if zero else "",
        "abc_wall_ms": round(1000 * wall, 1),
    }
    for name, _ in FLOWS:
        area, delay, cells = abc_res[name]
        row[f"{name}_area"] = area
        row[f"{name}_delay"] = delay if zero else ""
        row[f"{name}_cells"] = " ".join(f"{c}:{n}" for c, n in sorted(cells.items()))
    # dch (SAT sweeping) proves some trees compute a constant: one ZERO/ONE cell, area 0.
    row["constant"] = int(row["abc_dch_map_area"] == 0)
    return row


def main():
    quick = "--quick" in sys.argv
    sizes = [10, 50, 100, 500, 1000] if quick else [10, 25, 50, 100, 250, 500, 1000, 2000]
    seeds = range(2) if quick else range(5)
    trap_sizes = [20, 100, 500] if quick else [20, 40, 100, 250, 500, 1000, 2000]
    abc = abc_binary()
    TREES.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)

    # Same trees as experiment 1 (same generators, seeds and file names); arrivals all 0.
    jobs = [(p, "fixed") for p in sorted((REPO / "tests/cover/visible").glob("*.txt"))
            + sorted((REPO / "tests/my_tests").glob("*.txt"))]
    for n in sizes:
        for seed in seeds:
            p = TREES / f"rand_{n}_s{seed}.txt"
            p.write_text(random_tree(n, seed=seed), encoding="utf-8")
            jobs.append((p, "random"))
    for n in trap_sizes:
        for seed in seeds:
            p = TREES / f"trap_{n}_s{seed}.txt"
            p.write_text(trap_tree(n, seed=seed), encoding="utf-8")
            jobs.append((p, "trap"))
    # Read-once trees (common.clean_tree): nothing for strash or dch to share or simplify.
    for n in sizes:
        for seed in seeds:
            p = TREES / f"clean_{n}_s{seed}.txt"
            p.write_text(clean_tree(n, seed=seed), encoding="utf-8")
            jobs.append((p, "clean"))

    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for path, family in jobs:
            rows.append(run(abc, path, family, Path(tmp)))
    out = write_csv("abc_compare.csv", rows)
    report(rows)
    print(f"\nwrote {out}")


def report(rows):
    flows = [name for name, _ in FLOWS]
    print("# Experiment 2: our DP vs. ABC (same 9 cells, same trees)\n")
    print("Area baseline: the minimum tree-cover area, run.py map (dp_area) = Pareto (checked")
    print("on every tree). Gap: % more area than that. Negative: ABC is smaller.")
    print("Delay baseline: run.py delay (the Pareto DP).\n")
    print("## Fixed trees, area\n")
    table(["case", "nodes", "ANDs tree / strash", "min area (DP = Pareto)"] + flows,
          [[r["case"], r["nodes"], f"{r['tree_and2']} / {r['abc_and_after_strash']}",
            r["dp_area"]] + [r[f"{f}_area"] for f in flows]
           for r in rows if r["family"] == "fixed"])

    for family in ("random", "trap", "clean"):
        fam = [r for r in rows if r["family"] == family]
        by_n = {}
        for r in fam:
            by_n.setdefault(int(r["case"].split("_")[1]), []).append(r)
        print(f"\n## {NAMES[family]}, area (mean % over the minimum; worst)\n")
        table(["nodes", "trees", "constant", "ANDs merged by strash"] + flows,
              [[n, len(rs), sum(r["constant"] for r in rs),
                sum(r["tree_and2"] - r["abc_and_after_strash"] for r in rs)]
               + [gap_cell([pct(r[f"{f}_area"], r["dp_area"]) for r in rs]) for f in flows]
               for n, rs in sorted(by_n.items())])
        # The covers compared here usually have different delays (ABC is often faster), so
        # the area column is not an area at equal delay.
        print(f"\n## {NAMES[family]}, delay mode (mean root delay; mean % area vs. "
              "run.py delay's area, worst in brackets)\n")
        print("ABC's covers usually have a different (smaller) delay than run.py delay's, "
              "so these areas are not at equal delay.\n")
        table(["nodes", "run.py delay", "abc_map", "abc_dch_map",
               "abc_map: % area vs. run.py delay's area",
               "abc_dch_map: % area vs. run.py delay's area"],
              [[n, mean([r["dp_delay"] for r in rs]),
                mean([r["abc_map_delay"] for r in rs]), mean([r["abc_dch_map_delay"] for r in rs]),
                gap_cell([pct(r["abc_map_area"], r["dp_delay_area"]) for r in rs]),
                gap_cell([pct(r["abc_dch_map_area"], r["dp_delay_area"]) for r in rs])]
               for n, rs in sorted(by_n.items())])

    for family in ("all",) + tuple(NAMES):
        sel = rows if family == "all" else [r for r in rows if r["family"] == family]
        zero = [r for r in sel if r["arrivals_zero"]]
        title = "all trees" if family == "all" else NAMES[family]
        print(f"\n## Totals: {title}\n")
        tot = [["trees", len(sel), "", ""],
               ["function is constant (dch)", sum(r["constant"] for r in sel), "", ""]]
        for f in flows:
            diffs = [r[f"{f}_area"] - r["dp_area"] for r in sel]
            tot.append([f"{f} area vs minimum tree cover: smaller / same / larger",
                        sum(d < 0 for d in diffs), sum(d == 0 for d in diffs),
                        sum(d > 0 for d in diffs)])
        for f in ("abc_map", "abc_dch_map"):
            diffs = [r[f"{f}_delay"] - r["dp_delay"] for r in zero]
            tot.append([f"{f} delay vs run.py delay ({len(zero)} trees): faster / same / slower",
                        sum(d < 0 for d in diffs), sum(d == 0 for d in diffs),
                        sum(d > 0 for d in diffs)])
        table(["", "", "", ""], tot)


NAMES = {"fixed": "Fixed trees", "random": "Random trees", "trap": "Trap trees",
         "clean": "Read-once trees"}


def mean(xs):
    return round(sum(xs) / len(xs), 2)


def gap_cell(gaps):
    return f"{mean(gaps):+.1f} ({max(gaps, key=abs):+.1f})"


if __name__ == "__main__":
    main()
