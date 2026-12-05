"""One command for every covering method in this folder.

Runs greedy, DP or Pareto in area or delay mode on one subject tree, checks that the
cover is legal, prints it, and can save it to a mapping file and draw it as an SVG.

    python experiments/experiments.py FILE [-a ALGO ...] [-m MODE ...] [-o [OUT]] [-d [SVG]] [-q]

    -a, --algo   greedy | dp | pareto | all        (default: dp; several allowed)
    -m, --mode   area | delay | both               (default: area; several allowed)
    -o, --out    save the mapping file. With no value: experiments/results/out/
                 <design>_<algo>_<mode>.out. With a value and more than one run,
                 _<algo>_<mode> is added before the extension.
    -d, --draw   save an SVG of the cover. With no value: figures/<design>_<algo>_<mode>.svg.
                 Same naming rule as --out for several runs.
    -q, --quiet  print only the summary line of each run, not the cover

Which code runs:

    mode   greedy                     dp                          pareto
    area   greedy.greedy_cover        AIG.dp_area (src/cover.py)  pareto.pareto_cover
    delay  greedy.fastest_cover       dp_delay.delay_dp_cover     pareto.pareto_cover
                                                                  (= run.py delay)

Examples:

    python experiments/experiments.py tests/cover/visible/late.txt -a all -m both -q
    python experiments/experiments.py tests/cover/visible/late.txt -a pareto -m delay -o -d
    python experiments/experiments.py tests/my_tests/test_area_1.txt -a greedy -o greedy.out
"""
import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

from common import REPO, check_cover, cover_from_path, evaluate, format_cover, load
from dp_delay import delay_dp_cover
from greedy import fastest_cover, greedy_cover
from pareto import pareto_cover

ALGOS = ("greedy", "dp", "pareto")
MODES = ("area", "delay")


def _dp_area(aig):
    _, path = aig.dp_area()
    return cover_from_path(aig, path)


SOLVERS = {
    ("greedy", "area"): greedy_cover,
    ("greedy", "delay"): fastest_cover,
    ("dp", "area"): _dp_area,
    ("dp", "delay"): delay_dp_cover,
    ("pareto", "area"): lambda aig: pareto_cover(aig, "map"),
    ("pareto", "delay"): lambda aig: pareto_cover(aig, "delay"),
}


def _expand(values, every, alias):
    out = []
    for v in values:
        for x in (every if v == alias else (v,)):
            if x not in out:
                out.append(x)
    return out


def _target(value, default_dir, ext, design, algo, mode, many):
    """Path for an output file; value is True for 'use the default name'."""
    tag = f"{design}_{algo}_{mode}"
    if value is True:
        return REPO / default_dir / f"{tag}{ext}"
    p = Path(value)
    return p.with_name(f"{p.stem}_{algo}_{mode}{p.suffix or ext}") if many else p


def main():
    ap = argparse.ArgumentParser(
        prog="experiments.py",
        description="Cover a subject tree with greedy, DP or Pareto, in area or delay mode.")
    ap.add_argument("file", help="subject tree (.txt)")
    ap.add_argument("-a", "--algo", nargs="+", default=["dp"], choices=ALGOS + ("all",))
    ap.add_argument("-m", "--mode", nargs="+", default=["area"], choices=MODES + ("both",))
    ap.add_argument("-o", "--out", nargs="?", const=True, metavar="OUT",
                    help="save the mapping file (default name if no value)")
    ap.add_argument("-d", "--draw", nargs="?", const=True, metavar="SVG",
                    help="save an SVG drawing (default name if no value)")
    ap.add_argument("-q", "--quiet", action="store_true", help="print the summary only")
    args = ap.parse_args()

    algos = _expand(args.algo, ALGOS, "all")
    modes = _expand(args.mode, MODES, "both")
    runs = [(a, m) for a in algos for m in modes]
    many = len(runs) > 1
    design = Path(args.file).stem

    aig, t_parse = load(args.file)
    print(f"{design}: {len(aig.nodes)} nodes, {len(aig.inputs)} inputs "
          f"(parse + match {t_parse * 1000:.2f} ms)")

    for algo, mode in runs:
        t0 = time.perf_counter()
        cover = SOLVERS[algo, mode](aig)
        ms = (time.perf_counter() - t0) * 1000
        check_cover(aig, cover)
        area, delay = evaluate(aig, cover)
        # Same format as run.py: area mode has no DELAY line (draw reads the mode from it).
        text = format_cover(cover, area, delay if mode == "delay" else None) + "\n"

        print(f"\n[{algo} / {mode}]  AREA {area}  DELAY {delay}  "
              f"cells {len(cover)}  {ms:.2f} ms")
        if not args.quiet:
            print(text, end="")

        mapping = None
        if args.out:
            mapping = _target(args.out, "experiments/results/out", ".out",
                              design, algo, mode, many)
            mapping.parent.mkdir(parents=True, exist_ok=True)
            mapping.write_text(text, encoding="utf-8")
            print(f"  wrote {mapping}")

        if args.draw:
            from src.draw import draw
            svg = _target(args.draw, "figures", ".svg", design, algo, mode, many)
            svg.parent.mkdir(parents=True, exist_ok=True)
            if mapping is None:  # draw() reads a mapping file: use a temporary one
                fd, tmp = tempfile.mkstemp(suffix=".out")
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(text)
                try:
                    svg.write_text(draw(args.file, tmp), encoding="utf-8")
                finally:
                    os.remove(tmp)
            else:
                svg.write_text(draw(args.file, str(mapping)), encoding="utf-8")
            print(f"  wrote {svg}")


if __name__ == "__main__":
    sys.exit(main())
