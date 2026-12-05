"""Experiment 1: greedy vs. normal DP vs. Pareto fronts, in both modes.

Area mode (map):
    greedy  largest-pattern-first                (greedy.greedy_cover)
    DP      one min-area value per node          (src/cover.py dp_area, i.e. run.py map)
    Pareto  (area, arrival) front per node, min area then min arrival   (pareto.py)
Delay mode:
    greedy  fastest cover at every node, no area recovery   (greedy.fastest_cover)
    DP      one min-arrival value per node + top-down area recovery   (dp_delay.py)
    Pareto  (area, arrival) front per node      (src/cover.py dp_delay, i.e. run.py delay)

Runs on the public trees, the trees in tests/my_tests/, and random trees of growing
size written to experiments/trees/ (delay mode uses copies with random input
arrivals). Delay mode also runs trap trees (common.trap_tree), built so that the
one-value-per-node DP picks the wrong match at every copy of a small motif. Per-tree results go to experiments/results/exp1_area.csv and
exp1_delay.csv; Markdown tables are printed for the slides.

    python experiments/experiment1.py              # sizes 10 .. 2000, 5 seeds each
    python experiments/experiment1.py --quick      # fewer sizes and seeds

Times are in milliseconds, the best of REPEAT runs (single runs of a sub-millisecond
step are mostly noise). Parsing and matching are shared by every method and are not
included; each time is the covering step alone, cost tables plus backtracking.

Every cover is checked to be legal (common.check_cover: each subject node covered once,
by a real match), and the AREA / DELAY that run.py prints must be those of the cover it
prints. A failure there stops the run with an error, since the tables would be wrong.

Sanity checks (printed as WARNING lines): in area mode the DP and Pareto areas must
be equal and no greedy may be smaller; in delay mode every method except
largest-first must reach the same arrival, no method may have less area than
run.py delay, and run.py delay must agree with pareto.py's delay mode (an independent
reference, useful while dp_delay is being changed).
"""
import csv
import statistics
import sys
import time
from pathlib import Path

from common import REPO, check_cover, cover_from_path, evaluate, load, random_tree, trap_tree
from dp_delay import delay_dp_cover
from greedy import fastest_cover, greedy_cover
from pareto import front_sizes, pareto_cover, pareto_fronts

HERE = Path(__file__).resolve().parent
TREES = HERE / "trees"
RESULTS = HERE / "results"
MAX_ARRIVAL = 6  # random input arrivals in [0, MAX_ARRIVAL] for delay mode
REPEAT = 5  # timing: best of REPEAT runs


def timed(fn, *args):
    """(result, best time in ms over REPEAT runs). Every method is a pure function of
    the parsed tree, so repeating it does not change the result."""
    best = None
    for _ in range(REPEAT):
        t0 = time.perf_counter()
        out = fn(*args)
        t = time.perf_counter() - t0
        best = t if best is None else min(best, t)
    return out, round(1000 * best, 3)


def scored(aig, cover, who):
    """(area, root arrival) of a cover, after checking that it is legal."""
    try:
        check_cover(aig, cover)
    except ValueError as e:
        raise SystemExit(f"ERROR {who} on {aig.fileName}: illegal cover: {e}")
    return evaluate(aig, cover)


def pct(worse, best):
    return round(100 * (worse - best) / best, 1) if best else 0.0


def run_area(path):
    aig, _ = load(path)
    g_cover, t_greedy = timed(greedy_cover, aig)
    g_area, g_delay = scored(aig, g_cover, "greedy (largest first)")

    (dp_area, dp_path), t_dp = timed(aig.dp_area)
    dp_area_eval, dp_delay = scored(aig, cover_from_path(aig, dp_path), "run.py map (dp_area)")
    if dp_area_eval != dp_area:
        raise SystemExit(f"ERROR run.py map on {path}: prints AREA {dp_area}, its cover has area {dp_area_eval}")

    fronts, t_fronts = timed(pareto_fronts, aig)
    p_cover, t_pick = timed(pareto_cover, aig, "map", fronts)
    p_area, p_delay = scored(aig, p_cover, "pareto.py map")
    mean_front, max_front = front_sizes(aig, fronts)
    return {
        "case": Path(path).stem,
        "nodes": len(aig.nodes),
        "greedy_area": g_area, "greedy_delay": g_delay,
        "dp_area": dp_area, "dp_delay": dp_delay,
        "pareto_area": p_area, "pareto_delay": p_delay,
        "greedy_area_gap_pct": pct(g_area, p_area),
        "dp_delay_gap_pct": pct(dp_delay, p_delay),
        "mean_front": round(mean_front, 2), "max_front": max_front,
        "t_greedy_ms": t_greedy, "t_dp_ms": t_dp, "t_pareto_ms": round(t_fronts + t_pick, 3),
    }


def run_delay(path):
    aig, _ = load(path)
    g_cover, t_greedy = timed(fastest_cover, aig)
    g_area, g_delay = scored(aig, g_cover, "greedy (fastest per node)")
    l_area, l_delay = scored(aig, greedy_cover(aig), "greedy (largest first)")

    d_cover, t_dp = timed(delay_dp_cover, aig)
    d_area, d_delay = scored(aig, d_cover, "dp_delay.py")

    (p_area, p_path, p_delay), t_pareto = timed(aig.dp_delay)
    p_eval = scored(aig, cover_from_path(aig, p_path), "run.py delay (dp_delay)")
    if p_eval != (p_area, p_delay):
        raise SystemExit(f"ERROR run.py delay on {path}: prints AREA {p_area} DELAY {p_delay}, "
                         f"its cover has AREA {p_eval[0]} DELAY {p_eval[1]}")

    ref_area, ref_delay = scored(aig, pareto_cover(aig, "delay"), "pareto.py delay")
    return {
        "case": Path(path).stem,
        "nodes": len(aig.nodes),
        "greedy_delay": g_delay, "greedy_area": g_area,
        "dp_delay": d_delay, "dp_area": d_area,
        "pareto_delay": p_delay, "pareto_area": p_area,
        "greedy_area_gap_pct": pct(g_area, p_area),
        "dp_area_gap_pct": pct(d_area, p_area),
        "largest_delay": l_delay, "largest_area": l_area,
        "ref_delay": ref_delay, "ref_area": ref_area,
        "t_greedy_ms": t_greedy, "t_dp_ms": t_dp, "t_pareto_ms": t_pareto,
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


def spread(values):
    return f"{min(values)} / {statistics.mean(values):.1f} / {max(values)}"


def checks(area_rows, delay_rows):
    problems = []
    for r in area_rows:
        if r["dp_area"] != r["pareto_area"]:
            problems.append(f"area: DP area {r['dp_area']} != Pareto area {r['pareto_area']} on {r['case']}")
        if r["greedy_area"] < r["pareto_area"]:
            problems.append(f"area: greedy beat the optimum on {r['case']}")
        if r["dp_area"] == r["pareto_area"] and r["dp_delay"] < r["pareto_delay"]:
            problems.append(f"area: DP is faster than Pareto at the same area on {r['case']}")
    for r in delay_rows:
        if (r["pareto_delay"], r["pareto_area"]) != (r["ref_delay"], r["ref_area"]):
            problems.append(f"delay: run.py delay gives {r['pareto_delay']} / {r['pareto_area']}, "
                            f"pareto.py gives {r['ref_delay']} / {r['ref_area']} on {r['case']}")
        for m in ("greedy", "dp"):
            if r[f"{m}_delay"] != r["ref_delay"]:
                problems.append(f"delay: {m} delay {r[f'{m}_delay']} != optimum {r['ref_delay']} on {r['case']}")
            elif r[f"{m}_area"] < r["ref_area"]:
                problems.append(f"delay: {m} has less area than the optimum at the same delay on {r['case']}")
        if r["largest_delay"] < r["ref_delay"]:
            problems.append(f"delay: largest-first greedy is faster than the optimum on {r['case']}")
    return problems


def main():
    quick = "--quick" in sys.argv
    sizes = [10, 50, 100, 500, 1000] if quick else [10, 25, 50, 100, 250, 500, 1000, 2000]
    seeds = range(2) if quick else range(5)
    trap_sizes = [20, 100, 500] if quick else [20, 40, 100, 250, 500, 1000, 2000]

    TREES.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)

    fixed = sorted((REPO / "tests/cover/visible").glob("*.txt")) + sorted((REPO / "tests/my_tests").glob("*.txt"))
    random_area, random_delay = {}, {}
    for n in sizes:
        for seed in seeds:
            p = TREES / f"rand_{n}_s{seed}.txt"
            p.write_text(random_tree(n, seed=seed), encoding="utf-8")
            random_area.setdefault(n, []).append(p)
            p = TREES / f"rand_{n}_s{seed}_arr.txt"
            p.write_text(random_tree(n, seed=seed, max_arrival=MAX_ARRIVAL), encoding="utf-8")
            random_delay.setdefault(n, []).append(p)
    # Trap trees (common.trap_tree): built so that dp_delay.py's area estimate is wrong
    # at every motif copy. With all arrivals 0 every copy is critical; with random
    # arrivals most copies get slack and the DP's mistake mostly disappears.
    trap_zero, trap_arr = {}, {}
    for n in trap_sizes:
        for seed in seeds:
            p = TREES / f"trap_{n}_s{seed}.txt"
            p.write_text(trap_tree(n, seed=seed), encoding="utf-8")
            trap_zero.setdefault(n, []).append(p)
            p = TREES / f"trap_{n}_s{seed}_arr.txt"
            p.write_text(trap_tree(n, seed=seed, max_arrival=MAX_ARRIVAL), encoding="utf-8")
            trap_arr.setdefault(n, []).append(p)
    delay_families = {
        f"Random trees, input arrivals in [0, {MAX_ARRIVAL}]": random_delay,
        "Trap trees, all arrivals 0": trap_zero,
        f"Trap trees, input arrivals in [0, {MAX_ARRIVAL}]": trap_arr,
    }

    # ---- area mode -------------------------------------------------------
    fixed_area = [run_area(p) for p in fixed]
    area_families = {"Random trees": random_area, "Trap trees": trap_zero}
    area_runs = {name: {n: [run_area(p) for p in ps] for n, ps in fam.items()}
                 for name, fam in area_families.items()}
    all_area = fixed_area + [r for fam in area_runs.values() for rs in fam.values() for r in rs]
    out_a = write_csv("exp1_area.csv", all_area)

    print("# Area mode: greedy vs. DP vs. Pareto (area / delay)\n")
    print("DP and Pareto both reach the minimum area. Greedy's gap is extra area over that")
    print("minimum; DP's gap is how much later its root arrives than Pareto's cover of the")
    print("same area.\n")
    print("## Fixed trees\n")
    table(["case", "nodes", "greedy", "DP", "Pareto", "greedy: % more area than minimum",
           "DP: % later than Pareto",
           "front mean / max", "greedy ms", "DP ms", "Pareto ms"],
          [[r["case"], r["nodes"], f"{r['greedy_area']} / {r['greedy_delay']}",
            f"{r['dp_area']} / {r['dp_delay']}", f"{r['pareto_area']} / {r['pareto_delay']}",
            r["greedy_area_gap_pct"], r["dp_delay_gap_pct"], f"{r['mean_front']} / {r['max_front']}",
            r["t_greedy_ms"], r["t_dp_ms"], r["t_pareto_ms"]] for r in fixed_area])

    for name, fam in area_runs.items():
        print(f"## {name} (mean over {len(seeds)} seeds; gaps min / mean / max)\n")
        rows = []
        for rs in fam.values():
            m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
            rows.append([rs[0]["nodes"], f"{m('greedy_area'):.1f} / {m('greedy_delay'):.1f}",
                         f"{m('dp_area'):.1f} / {m('dp_delay'):.1f}",
                         f"{m('pareto_area'):.1f} / {m('pareto_delay'):.1f}",
                         spread([r["greedy_area_gap_pct"] for r in rs]),
                         spread([r["dp_delay_gap_pct"] for r in rs]),
                         f"{m('mean_front'):.2f} / {max(r['max_front'] for r in rs)}",
                         f"{m('t_greedy_ms'):.3f}", f"{m('t_dp_ms'):.3f}", f"{m('t_pareto_ms'):.3f}"])
        table(["nodes", "greedy", "DP", "Pareto", "greedy: % more area than minimum",
               "DP: % later than Pareto",
               "front mean / max", "greedy ms", "DP ms", "Pareto ms"], rows)

    # ---- delay mode ------------------------------------------------------
    fixed_delay = [run_delay(p) for p in fixed]
    families = {name: {n: [run_delay(p) for p in ps] for n, ps in fam.items()}
                for name, fam in delay_families.items()}
    all_delay = fixed_delay + [r for fam in families.values() for rs in fam.values() for r in rs]
    out_d = write_csv("exp1_delay.csv", all_delay)

    delay_header = ["greedy", "DP", "Pareto", "greedy: % more area than Pareto",
                    "DP: % more area than Pareto", "largest-first", "greedy ms", "DP ms", "Pareto ms"]
    print("# Delay mode: greedy vs. DP vs. Pareto (delay / area)\n")
    print("Greedy, DP and Pareto all reach the minimum delay (largest-first does not; shown for")
    print("reference). Gaps are extra area over Pareto (run.py delay), the exact minimum area at")
    print("that delay.\n")
    print("## Fixed trees\n")
    table(["case", "nodes"] + delay_header,
          [[r["case"], r["nodes"], f"{r['greedy_delay']} / {r['greedy_area']}",
            f"{r['dp_delay']} / {r['dp_area']}", f"{r['pareto_delay']} / {r['pareto_area']}",
            r["greedy_area_gap_pct"], r["dp_area_gap_pct"],
            f"{r['largest_delay']} / {r['largest_area']}",
            r["t_greedy_ms"], r["t_dp_ms"], r["t_pareto_ms"]] for r in fixed_delay])

    for name, fam in families.items():
        print(f"## {name} (mean over {len(seeds)} seeds; gaps min / mean / max)\n")
        rows = []
        for rs in fam.values():
            m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
            rows.append([rs[0]["nodes"], f"{m('greedy_delay'):.1f} / {m('greedy_area'):.1f}",
                         f"{m('dp_delay'):.1f} / {m('dp_area'):.1f}",
                         f"{m('pareto_delay'):.1f} / {m('pareto_area'):.1f}",
                         spread([r["greedy_area_gap_pct"] for r in rs]),
                         spread([r["dp_area_gap_pct"] for r in rs]),
                         f"{m('largest_delay'):.1f} / {m('largest_area'):.1f}",
                         f"{m('t_greedy_ms'):.3f}", f"{m('t_dp_ms'):.3f}", f"{m('t_pareto_ms'):.3f}"])
        table(["nodes"] + delay_header, rows)


    problems = checks(all_area, all_delay)
    print("\n".join("WARNING " + p for p in problems) if problems else "Sanity checks passed.")
    print(f"wrote {out_a.relative_to(REPO)} and {out_d.relative_to(REPO)}")


if __name__ == "__main__":
    main()
