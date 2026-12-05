"""Small worked examples for experiment 2: one mechanism per tree, our cover next to ABC's.

The trees in experiments/showcase/ are a few nodes each, small enough to draw on a slide;
each file's first comment line says what it shows. Two trees from the other experiments are
added: late.txt (ABC's map -a misses the XNOR2 our DP finds) and clean_10_s0 (a read-once
tree where only polarity separates the two).

For each tree it prints our area-mode cover (run.py map; run.py delay where it differs) and
ABC's mapped netlist for each flow, gate by gate, with area and delay (all inputs at 0).
Every ABC netlist is checked with cec, as in abc_compare.py.

    python3 experiments/abc_showcase.py          # writes experiments/results/abc_showcase.md
"""
import re
import tempfile
from pathlib import Path

from abc_compare import FLOWS, abc_binary, ours, run_abc, score_mapped, to_blif
from common import REPO, cover_from_path, load
from experiment1 import RESULTS, TREES

HERE = Path(__file__).resolve().parent
CASES = sorted((HERE / "showcase").glob("*.txt")) + [
    REPO / "tests/cover/visible/late.txt",
    TREES / "clean_10_s0.txt",  # written by abc_compare.py
]
NOTES = {
    "late": "# DP wins on area: the exact tree cover is XNOR2 + NOR2 (area 11); ABC's map -a "
            "does not pick XNOR2 here (area 14); amap finds it. Inputs arrive late (c, e at 4, "
            "f at 2): every delay below uses those arrivals, but ABC mapped without them "
            "(its BLIF reader drops .arrival), so its delay mapping is not aimed at them.",
    "clean_10_s0": "# Read-once (no redundancy): ABC builds n4 = AOI21(i7, i6, NAND3(i5, !i4, i3)), "
                   "reading the AND n5 as INV(INV(n5)); the tree cover pays for three AND2.",
}


def tree_lines(path):
    return [l for l in Path(path).read_text().splitlines()
            if l.startswith((".inputs", ".node", ".root", ".arrival"))]


def cover_lines(aig, path):
    cover = cover_from_path(aig, path)
    return [f"{node} = {p}({', '.join(ins)})" for node, (p, ins) in sorted(cover.items())]


def gate_lines(blif_text):
    out = []
    for line in blif_text.splitlines():
        if line.startswith(".gate"):
            parts = line.split()
            pins = dict(p.split("=", 1) for p in parts[2:])
            o = pins.pop("O")
            out.append(f"{o} = {parts[1]}({', '.join(pins.values())})")
    return out


def main():
    abc = abc_binary()
    md = ["# Experiment 2: worked examples (our cover vs. ABC's netlist)\n",
          "Area and delay with the project's cells; delay with every input at 0.\n"]
    for path in CASES:
        if not path.exists():
            raise SystemExit(f"ERROR {path} missing: run abc_compare.py first")
        aig, _ = load(path)
        first = Path(path).read_text().splitlines()[0]
        note = NOTES.get(path.stem, first)
        a_area, a_delay, _, d_area, d_delay = ours(aig)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            blif = work / "in.blif"
            to_blif(aig, blif)
            res, ands, _ = run_abc(abc, blif, work)
            netlists = {name: re.sub(r"\\\n", " ", (work / f"{name}.blif").read_text())
                        for name, _ in FLOWS}

        md.append(f"## {path.stem}\n")
        md.append(note.lstrip("# ") + "\n")
        md.append("```\n" + "\n".join(tree_lines(path)) + "\n```\n")
        rows = [("run.py map", a_area, a_delay, "; ".join(cover_lines(aig, aig.dp_area()[1])))]
        if (d_area, d_delay) != (a_area, a_delay):
            rows.append(("run.py delay", d_area, d_delay,
                         "; ".join(cover_lines(aig, aig.dp_delay()[1]))))
        for name, flow in FLOWS:
            text = netlists[name]
            inputs = re.search(r"^\.inputs\s+(.*)$", text, re.M).group(1).split()
            # Same arrivals as ours (only late.txt has any); ABC itself mapped with all 0.
            area, delay, _ = score_mapped(text, inputs, aig.arrival_times)
            gates = gate_lines(text)
            rows.append((f"ABC {flow}", area, delay, "; ".join(gates) or "(constant)"))
        md.append("| method | area | delay | cells |")
        md.append("|---|---|---|---|")
        md += [f"| {m} | {a} | {d} | `{c}` |" for m, a, d, c in rows]
        md.append(f"\nAND nodes: {sum(1 for n in aig.nodes if len(aig.graph[n]) == 2)} in the "
                  f"tree, {ands} after strash.\n")
    out = RESULTS / "abc_showcase.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
