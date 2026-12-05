"""Numbers and plots for the handout's "Report (in your slides)" items.

    python experiments/report_items.py

1. late.txt: area and root arrival of the area-mode and timing-mode covers.
2. late.txt: every cover of the tree is enumerated (brute force, the tree is small); for
   each root arrival some cover reaches, the minimum area. Plot: results/late_curve.png,
   with the two covers of item 1 marked.
3. Matching the AND2 inputs in one order only: dp_area (src/cover.py, unchanged) with every
   cell's pattern list cut to its first variant, against the full list. Run on aoi21.txt,
   on a mirrored copy (trees/aoi21_mirror.txt) and on every fixed tree.
4. Run time of both modes (dp_area = run.py map, dp_delay = run.py delay) on random trees
   up to 2000 nodes, and how the timing mode's time per node grows with the number of
   (area, arrival) points it keeps per node. Plot: results/runtime_report.png.

Prints Markdown. Needs matplotlib for the plots.
"""
import copy
from collections import Counter
import itertools
import statistics
import time

from common import REPO, evaluate, load, masks, random_tree
from pareto import front_sizes, pareto_fronts

RESULTS = REPO / "experiments" / "results"
TREES = REPO / "experiments" / "trees"
LATE = REPO / "tests" / "cover" / "visible" / "late.txt"
AOI = REPO / "tests" / "cover" / "visible" / "aoi21.txt"
FIXED = sorted((REPO / "tests/cover/visible").glob("*.txt")) + sorted((REPO / "tests/my_tests").glob("*.txt"))


def all_covers(aig, node):
    """Every cover of the subtree at node, as dicts node -> (pattern, inputs)."""
    out = []
    for pattern, inputs in aig.matches[node]:
        subs = [all_covers(aig, s) if s not in aig.inputs else [{}] for s in inputs]
        for combo in itertools.product(*subs):
            cover = {node: (pattern, inputs)}
            for c in combo:
                cover.update(c)
            out.append(cover)
    return out


def best_of(fn, repeat=5):
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best * 1000


def item_1_2():
    aig, _ = load(LATE)
    a_area, a_path = aig.dp_area()
    d_area, _, d_delay = aig.dp_delay()
    covers = all_covers(aig, aig.root)
    points = sorted({evaluate(aig, c) for c in covers}, key=lambda p: (p[1], p[0]))
    best = {}
    for area, arr in points:
        best[arr] = min(area, best.get(arr, area))
    # area-mode cover's arrival
    from pareto import pareto_cover
    area_cover = pareto_cover(aig, "map")
    _, a_delay = evaluate(aig, area_cover)
    print("## 1-2. late.txt\n")
    print(f"area mode: area {a_area}, root arrival {a_delay}; cells {sorted(p for p, _ in area_cover.values())}")
    print(f"timing mode: area {d_area}, root arrival {d_delay}")
    print(f"{len(covers)} legal covers, {len(points)} distinct (area, arrival) pairs\n")
    print("| root arrival | minimum area |\n|---|---|")
    for arr in sorted(best):
        print(f"| {arr} | {best[arr]} |")
    print()

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.scatter([p[1] for p in points], [p[0] for p in points], s=22, color="#c9c9c9", zorder=1,
               label="every cover")
    xs = sorted(best)
    ax.plot(xs, [best[x] for x in xs], color="#00a37a", linewidth=2, zorder=2)
    ax.scatter(xs, [best[x] for x in xs], s=36, color="#00a37a", zorder=3)
    ax.scatter([a_delay], [a_area], s=140, facecolor="none", edgecolor="#f47230", linewidth=2.2, zorder=4)
    ax.annotate(f"area mode ({a_area}, {a_delay})", (a_delay, a_area), xytext=(10, -16),
                textcoords="offset points", color=TEXT, fontsize=9)
    ax.scatter([d_delay], [d_area], s=140, facecolor="none", edgecolor="#257de0", linewidth=2.2, zorder=4)
    ax.annotate(f"timing mode ({d_area}, {d_delay})", (d_delay, d_area), xytext=(10, 6),
                textcoords="offset points", color=TEXT, fontsize=9)
    ax.set_ylim(8.5, max(p[0] for p in points) + 1.5)
    ax.set_xlabel("root arrival", color=MUTED)
    ax.set_ylabel("area", color=MUTED)
    ax.set_title("late.txt: minimum area for each root arrival", loc="left", fontsize=11, color=TEXT)
    ax.grid(True, color=GRID)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=MUTED)
    ax.set_xticks(range(min(xs), max(p[1] for p in points) + 1))
    fig.tight_layout()
    fig.savefig(RESULTS / "late_curve.png", dpi=200)
    plt.close(fig)


def cells(path):
    return " ".join(f"{k}x{v}" if v > 1 else k for k, v in sorted(Counter(c for c, _ in path).items()))


def item_3():
    mirror = TREES / "aoi21_mirror.txt"
    TREES.mkdir(exist_ok=True)
    mirror.write_text(
        "# aoi21.txt with the AND2's inputs swapped: INV(AND2) on the left, INV on the right.\n"
        ".inputs a b c\n.node t1 AND2 b c\n.node t2 INV t1\n.node t3 INV a\n"
        ".node t4 AND2 t2 t3\n.root t4\n", encoding="utf-8")
    saved = copy.deepcopy(masks)
    rows = []
    for path in [AOI, mirror] + [f for f in FIXED if f != AOI]:
        aig, _ = load(path)
        full, full_path = aig.dp_area()
        for m in masks.values():
            m["patterns"] = m["patterns"][:1]
        aig, _ = load(path)
        one, one_path = aig.dp_area()
        masks.clear()
        masks.update(copy.deepcopy(saved))
        rows.append((path.stem, full, one, cells(full_path), cells(one_path)))
    print("## 3. One input order only (first pattern variant of each cell)\n")
    print("| tree | both orders | one order | cells, both | cells, one order |\n|---|---|---|---|---|")
    for name, full, one, cf, co in rows:
        if name in ("aoi21", "aoi21_mirror") or full != one:
            print(f"| {name} | {full} | {one} | {cf} | {co} |")
    print(f"\n{sum(r[1] != r[2] for r in rows)} of {len(rows)} trees change.\n")


def item_4():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sizes = [10, 25, 50, 100, 250, 500, 1000, 2000]
    seeds = range(3)
    by_size = []
    for n in sizes:
        ta, td, fr = [], [], []
        for s in seeds:
            p = TREES / f"rep_{n}_s{s}.txt"
            p.write_text(random_tree(n, seed=s, max_arrival=6), encoding="utf-8")
            aig, _ = load(p)
            ta.append(best_of(aig.dp_area))
            td.append(best_of(aig.dp_delay))
            fr.append(front_sizes(aig, pareto_fronts(aig))[0])
        by_size.append((n, statistics.mean(ta), statistics.mean(td), statistics.mean(fr)))
    print("## 4a. Run time (ms, best of 5, mean of 3 seeds), random trees, arrivals in [0, 6]\n")
    print("| nodes | run.py map | run.py delay | delay / map | mean points per node |\n|---|---|---|---|---|")
    for n, a, d, f in by_size:
        print(f"| {n} | {a:.3f} | {d:.3f} | {d / a:.1f} | {f:.2f} |")

    spreads = [0, 2, 6, 12, 25, 50, 100, 200]
    by_spread = []
    for m in spreads:
        tn, fr, mx = [], [], []
        for s in seeds:
            p = TREES / f"rep_1000_arr{m}_s{s}.txt"
            p.write_text(random_tree(1000, seed=s, max_arrival=m), encoding="utf-8")
            aig, _ = load(p)
            t = best_of(aig.dp_delay)
            tn.append(1000 * t / len(aig.nodes))
            mean_f, max_f = front_sizes(aig, pareto_fronts(aig))
            fr.append(mean_f)
            mx.append(max_f)
        by_spread.append((m, statistics.mean(fr), max(mx), statistics.mean(tn)))
    print("\n## 4b. 1000-node trees, wider input arrival ranges (run.py delay)\n")
    print("| arrivals in | mean points per node | max | µs per node |\n|---|---|---|---|")
    for m, f, x, t in by_spread:
        print(f"| [0, {m}] | {f:.2f} | {x} | {t:.1f} |")
    print()

    TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
    fig, (l, r) = plt.subplots(1, 2, figsize=(12, 4.6))
    ns = [b[0] for b in by_size]
    for idx, label, c, mk in ((1, "run.py map", "#f47230", "s"), (2, "run.py delay", "#00a37a", "^")):
        ys = [b[idx] for b in by_size]
        l.plot(ns, ys, color=c, marker=mk, linewidth=2, markersize=6, markeredgecolor="white")
        l.annotate(label, (ns[-1], ys[-1]), xytext=(6, 0), textcoords="offset points", va="center",
                   fontsize=9, color=TEXT)
    l.set_xscale("log")
    l.set_yscale("log")
    l.set_title("Covering time against tree size", loc="left", fontsize=11, color=TEXT, pad=20)
    l.text(0, 1.02, "random trees, arrivals in [0, 6]; best of 5 runs, mean of 3 seeds",
           transform=l.transAxes, fontsize=8.5, color=MUTED, va="bottom")
    l.set_xlabel("subject nodes", color=MUTED)
    l.set_ylabel("time (ms)", color=MUTED)
    xs = [max(b[0], 1) for b in by_spread]
    ts = [b[3] for b in by_spread]
    r.plot(xs, ts, color="#00a37a", marker="^", linewidth=2, markersize=6, markeredgecolor="white")
    for x, (m, f, mx, t) in zip(xs, by_spread):
        r.annotate(f"k={f:.2f}\nmax {mx}",(x, t), xytext=(0, 10), textcoords="offset points",
                   fontsize=7.5, color=MUTED, ha="center")
    r.set_xscale("log")
    r.set_ylim(0, max(ts) * 1.6)
    r.set_xticks(xs)
    r.set_xticklabels([str(b[0]) for b in by_spread])
    r.set_title("Timing mode: time per node as input arrivals spread", loc="left", fontsize=11, color=TEXT, pad=20)
    r.text(0, 1.02, "1000-node trees; k = mean (area, arrival) points kept per node",
           transform=r.transAxes, fontsize=8.5, color=MUTED, va="bottom")
    r.set_xlabel("latest input arrival (inputs uniform in [0, x])", color=MUTED)
    r.set_ylabel("µs per node", color=MUTED)
    for ax in (l, r):
        ax.grid(True, color=GRID)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=MUTED)
    fig.tight_layout(rect=(0, 0, 0.97, 1), w_pad=4)
    fig.savefig(RESULTS / "runtime_report.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    item_1_2()
    item_3()
    item_4()
