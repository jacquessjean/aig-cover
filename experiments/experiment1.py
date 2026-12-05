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
arrivals). Per-tree results go to experiments/results/exp1_area.csv and
exp1_delay.csv; Markdown tables are printed for the slides.

    python experiments/experiment1.py              # sizes 10 .. 2000, 5 seeds each
    python experiments/experiment1.py --quick      # fewer sizes and seeds

Times are in milliseconds. Parsing and matching are shared by every method and are
not included; each time is the covering step alone.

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

from common import REPO, cover_from_path, evaluate, load, random_tree
from dp_delay import delay_dp_cover
from greedy import fastest_cover, greedy_cover
from pareto import front_sizes, pareto_cover, pareto_fronts

HERE = Path(__file__).resolve().parent
TREES = HERE / "trees"
RESULTS = HERE / "results"
MAX_ARRIVAL = 6  # random input arrivals in [0, MAX_ARRIVAL] for delay mode


def timed(fn, *args):
    t0 = time.perf_counter()
    out = fn(*args)
    return out, round(1000 * (time.perf_counter() - t0), 3)


def pct(worse, best):
    return round(100 * (worse - best) / best, 1) if best else 0.0


def run_area(path):
    aig, _ = load(path)
    g_cover, t_greedy = timed(greedy_cover, aig)
    g_area, g_delay = evaluate(aig, g_cover)

    (dp_area, dp_path), t_dp = timed(aig.dp_area)
    dp_area_eval, dp_delay = evaluate(aig, cover_from_path(aig, dp_path))
    assert dp_area_eval == dp_area, f"dp_area reports {dp_area}, its cover has area {dp_area_eval}"

    fronts, t_fronts = timed(pareto_fronts, aig)
    p_cover, t_pick = timed(pareto_cover, aig, "map", fronts)
    p_area, p_delay = evaluate(aig, p_cover)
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
    g_area, g_delay = evaluate(aig, g_cover)
    l_area, l_delay = evaluate(aig, greedy_cover(aig))

    d_cover, t_dp = timed(delay_dp_cover, aig)
    d_area, d_delay = evaluate(aig, d_cover)

    (p_area, _, p_delay), t_pareto = timed(aig.dp_delay)

    ref_area, ref_delay = evaluate(aig, pareto_cover(aig, "delay"))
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

    # ---- area mode -------------------------------------------------------
    fixed_area = [run_area(p) for p in fixed]
    rand_area = {n: [run_area(p) for p in ps] for n, ps in random_area.items()}
    all_area = fixed_area + [r for rs in rand_area.values() for r in rs]
    out_a = write_csv("exp1_area.csv", all_area)

    print("# Area mode: greedy vs. DP vs. Pareto (area / delay)\n")
    print("## Fixed trees\n")
    table(["case", "nodes", "greedy", "DP", "Pareto", "greedy area gap %", "DP delay gap %",
           "front mean / max", "greedy ms", "DP ms", "Pareto ms"],
          [[r["case"], r["nodes"], f"{r['greedy_area']} / {r['greedy_delay']}",
            f"{r['dp_area']} / {r['dp_delay']}", f"{r['pareto_area']} / {r['pareto_delay']}",
            r["greedy_area_gap_pct"], r["dp_delay_gap_pct"], f"{r['mean_front']} / {r['max_front']}",
            r["t_greedy_ms"], r["t_dp_ms"], r["t_pareto_ms"]] for r in fixed_area])

    print(f"## Random trees (mean over {len(seeds)} seeds; gaps min / mean / max)\n")
    rows = []
    for n, rs in rand_area.items():
        m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
        rows.append([n, f"{m('greedy_area'):.1f} / {m('greedy_delay'):.1f}",
                     f"{m('dp_area'):.1f} / {m('dp_delay'):.1f}",
                     f"{m('pareto_area'):.1f} / {m('pareto_delay'):.1f}",
                     spread([r["greedy_area_gap_pct"] for r in rs]),
                     spread([r["dp_delay_gap_pct"] for r in rs]),
                     f"{m('mean_front'):.2f} / {max(r['max_front'] for r in rs)}",
                     f"{m('t_greedy_ms'):.3f}", f"{m('t_dp_ms'):.3f}", f"{m('t_pareto_ms'):.3f}"])
    table(["nodes", "greedy", "DP", "Pareto", "greedy area gap %", "DP delay gap %",
           "front mean / max", "greedy ms", "DP ms", "Pareto ms"], rows)

    # ---- delay mode ------------------------------------------------------
    fixed_delay = [run_delay(p) for p in fixed]
    rand_delay = {n: [run_delay(p) for p in ps] for n, ps in random_delay.items()}
    all_delay = fixed_delay + [r for rs in rand_delay.values() for r in rs]
    out_d = write_csv("exp1_delay.csv", all_delay)

    print("# Delay mode: greedy vs. DP vs. Pareto (delay / area)\n")
    print("## Fixed trees\n")
    table(["case", "nodes", "greedy", "DP", "Pareto", "greedy area gap %", "DP area gap %",
           "largest-first", "greedy ms", "DP ms", "Pareto ms"],
          [[r["case"], r["nodes"], f"{r['greedy_delay']} / {r['greedy_area']}",
            f"{r['dp_delay']} / {r['dp_area']}", f"{r['pareto_delay']} / {r['pareto_area']}",
            r["greedy_area_gap_pct"], r["dp_area_gap_pct"],
            f"{r['largest_delay']} / {r['largest_area']}",
            r["t_greedy_ms"], r["t_dp_ms"], r["t_pareto_ms"]] for r in fixed_delay])

    print(f"## Random trees, input arrivals in [0, {MAX_ARRIVAL}] "
          f"(mean over {len(seeds)} seeds; gaps min / mean / max)\n")
    rows = []
    for n, rs in rand_delay.items():
        m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
        rows.append([n, f"{m('greedy_delay'):.1f} / {m('greedy_area'):.1f}",
                     f"{m('dp_delay'):.1f} / {m('dp_area'):.1f}",
                     f"{m('pareto_delay'):.1f} / {m('pareto_area'):.1f}",
                     spread([r["greedy_area_gap_pct"] for r in rs]),
                     spread([r["dp_area_gap_pct"] for r in rs]),
                     f"{m('largest_delay'):.1f} / {m('largest_area'):.1f}",
                     f"{m('t_greedy_ms'):.3f}", f"{m('t_dp_ms'):.3f}", f"{m('t_pareto_ms'):.3f}"])
    table(["nodes", "greedy", "DP", "Pareto", "greedy area gap %", "DP area gap %",
           "largest-first", "greedy ms", "DP ms", "Pareto ms"], rows)

    problems = checks(all_area, all_delay)
    print("\n".join("WARNING " + p for p in problems) if problems else "Sanity checks passed.")
    print(f"wrote {out_a.relative_to(REPO)} and {out_d.relative_to(REPO)}")


if __name__ == "__main__":
    main()
