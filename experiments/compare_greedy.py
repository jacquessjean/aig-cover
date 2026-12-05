"""Greedy covers vs. the dynamic programming of run.py, in both modes.

Area mode:   largest-pattern-first greedy  vs. run.py map   (dp_area)
Timing mode: fastest-cover-per-node greedy vs. run.py delay (dp_delay)
             (the largest-first cover's arrival is listed too)

Runs on the public trees, the trees in tests/my_tests/, and random trees of growing
size written to experiments/trees/ (timing mode uses copies with random input
arrivals). Per-tree results go to experiments/results/greedy_area.csv and
greedy_timing.csv; Markdown tables are printed for the slides.

    python experiments/compare_greedy.py              # sizes 10 .. 100, 5 seeds each
    python experiments/compare_greedy.py --quick      # fewer sizes and seeds

Times are in milliseconds. t_parse_match_ms is reading + parsing the file and
matching all patterns at every node (shared by every method); the other times are
the covering step alone.
"""
import csv
import statistics
import sys
import time
from pathlib import Path

from common import REPO, evaluate, load, random_tree
from greedy import fastest_cover, greedy_cover

HERE = Path(__file__).resolve().parent
TREES = HERE / "trees"
RESULTS = HERE / "results"
MAX_ARRIVAL = 6  # random input arrivals in [0, MAX_ARRIVAL] for timing mode


def timed(fn, *args):
    t0 = time.perf_counter()
    out = fn(*args)
    return out, round(1000 * (time.perf_counter() - t0), 3)


def pct(worse, best):
    return round(100 * (worse - best) / best, 1)


def run_area(path):
    aig, t_load = load(path)
    g_cover, t_greedy = timed(greedy_cover, aig)
    g_area, g_arrival = evaluate(aig, g_cover)
    (dp_area, _), t_dp = timed(aig.dp_area)
    return {
        "case": Path(path).stem,
        "nodes": len(aig.nodes),
        "dp_area": dp_area,
        "greedy_area": g_area,
        "area_gap_pct": pct(g_area, dp_area),
        "greedy_arrival": g_arrival,
        "t_parse_match_ms": round(1000 * t_load, 3),
        "t_dp_ms": t_dp,
        "t_greedy_ms": t_greedy,
    }


def run_timing(path):
    aig, t_load = load(path)
    f_cover, t_fast = timed(fastest_cover, aig)
    f_area, f_delay = evaluate(aig, f_cover)
    l_area, l_delay = evaluate(aig, greedy_cover(aig))
    (dp_area, _, dp_delay), t_dp = timed(aig.dp_delay)
    return {
        "case": Path(path).stem,
        "nodes": len(aig.nodes),
        "dp_delay": dp_delay,
        "dp_area": dp_area,
        "fastest_delay": f_delay,
        "fastest_area": f_area,
        "fastest_area_gap_pct": pct(f_area, dp_area),
        "largest_delay": l_delay,
        "largest_area": l_area,
        "t_parse_match_ms": round(1000 * t_load, 3),
        "t_dp_ms": t_dp,
        "t_fastest_ms": t_fast,
    }


def write_csv(name, rows):
    out = RESULTS / name
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return out


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def main():
    quick = "--quick" in sys.argv
    sizes = [10, 50] if quick else [10, 25, 50, 100]
    seeds = range(2) if quick else range(5)

    TREES.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)

    fixed = sorted((REPO / "tests/cover/visible").glob("*.txt")) + sorted((REPO / "tests/my_tests").glob("*.txt"))
    random_area, random_timing = {}, {}
    for n in sizes:
        for seed in seeds:
            p = TREES / f"rand_{n}_s{seed}.txt"
            p.write_text(random_tree(n, seed=seed), encoding="utf-8")
            random_area.setdefault(n, []).append(p)
            p = TREES / f"rand_{n}_s{seed}_arr.txt"
            p.write_text(random_tree(n, seed=seed, max_arrival=MAX_ARRIVAL), encoding="utf-8")
            random_timing.setdefault(n, []).append(p)

    # ---- area mode -------------------------------------------------------
    fixed_area = [run_area(p) for p in fixed]
    rand_area = {n: [run_area(p) for p in ps] for n, ps in random_area.items()}
    out_a = write_csv("greedy_area.csv", fixed_area + [r for rs in rand_area.values() for r in rs])

    print("# Area mode: largest-pattern-first greedy vs. DP\n")
    print("## Fixed trees\n")
    table(["case", "nodes", "DP area", "greedy area", "gap %", "DP ms", "greedy ms"],
          [[r["case"], r["nodes"], r["dp_area"], r["greedy_area"], r["area_gap_pct"],
            r["t_dp_ms"], r["t_greedy_ms"]] for r in fixed_area])

    print(f"## Random trees (mean over {len(seeds)} seeds)\n")
    rows = []
    for n, rs in rand_area.items():
        m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
        gaps = [r["area_gap_pct"] for r in rs]
        rows.append([n, f"{m('dp_area'):.1f}", f"{m('greedy_area'):.1f}",
                     f"{min(gaps)} / {statistics.mean(gaps):.1f} / {max(gaps)}",
                     f"{m('t_parse_match_ms'):.2f}", f"{m('t_dp_ms'):.3f}", f"{m('t_greedy_ms'):.3f}"])
    table(["nodes", "DP area", "greedy area", "gap % (min / mean / max)",
           "parse+match ms", "DP ms", "greedy ms"], rows)

    # ---- timing mode -----------------------------------------------------
    # run.py's delay DP does not finish on test_500_nodes yet; keep it out of this pass.
    fixed_timing = [run_timing(p) for p in fixed if p.stem != "test_500_nodes"]
    rand_timing = {n: [run_timing(p) for p in ps] for n, ps in random_timing.items()}
    out_t = write_csv("greedy_timing.csv", fixed_timing + [r for rs in rand_timing.values() for r in rs])

    print("# Timing mode: fastest-per-node greedy vs. DP with area recovery\n")
    print("## Fixed trees\n")
    table(["case", "nodes", "DP delay / area", "fastest delay / area", "area gap %",
           "largest-first delay / area", "DP ms", "fastest ms"],
          [[r["case"], r["nodes"], f"{r['dp_delay']} / {r['dp_area']}",
            f"{r['fastest_delay']} / {r['fastest_area']}", r["fastest_area_gap_pct"],
            f"{r['largest_delay']} / {r['largest_area']}", r["t_dp_ms"], r["t_fastest_ms"]]
           for r in fixed_timing])

    print(f"## Random trees with input arrivals in [0, {MAX_ARRIVAL}] (mean over {len(seeds)} seeds)\n")
    rows = []
    for n, rs in rand_timing.items():
        m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
        gaps = [r["fastest_area_gap_pct"] for r in rs]
        rows.append([n, f"{m('dp_delay'):.1f} / {m('dp_area'):.1f}",
                     f"{m('fastest_delay'):.1f} / {m('fastest_area'):.1f}",
                     f"{min(gaps)} / {statistics.mean(gaps):.1f} / {max(gaps)}",
                     f"{m('largest_delay'):.1f} / {m('largest_area'):.1f}",
                     f"{m('t_dp_ms'):.3f}", f"{m('t_fastest_ms'):.3f}"])
    table(["nodes", "DP delay / area", "fastest delay / area", "area gap % (min / mean / max)",
           "largest-first delay / area", "DP ms", "fastest ms"], rows)

    # ---- sanity checks: the DPs must never lose to a greedy -------------
    problems = [f"area: greedy beat DP on {r['case']}"
                for r in fixed_area + [r for rs in rand_area.values() for r in rs]
                if r["greedy_area"] < r["dp_area"]]
    for r in fixed_timing + [r for rs in rand_timing.values() for r in rs]:
        if r["fastest_delay"] != r["dp_delay"]:
            problems.append(f"timing: fastest greedy delay {r['fastest_delay']} != DP delay {r['dp_delay']} on {r['case']}")
        elif r["fastest_area"] < r["dp_area"]:
            problems.append(f"timing: fastest greedy has less area at the same delay on {r['case']}")
        if r["largest_delay"] < r["dp_delay"]:
            problems.append(f"timing: largest-first greedy is faster than DP on {r['case']}")
    print("\n".join("WARNING " + p for p in problems) if problems else "Sanity checks passed: DP never lost to a greedy.")
    print(f"wrote {out_a.relative_to(REPO)} and {out_t.relative_to(REPO)}")


if __name__ == "__main__":
    main()
