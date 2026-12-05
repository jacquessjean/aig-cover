"""Slack-budgeted DP (slack_dp.py) against the one-value-per-node delay DP (dp_delay.py).

Both run in delay mode with the target delay at the minimum root arrival, on the same
trees as experiment 1: the fixed trees, the random trees with input arrivals, and the trap
trees (all arrivals 0, and with random arrivals). For each tree it records both covers'
delay and area, whether the two covers are the same, and both run times.

Finding: on trees the two methods choose the same cover. The slack-budgeted DP walks every
node in reverse topological order and takes the minimum required time over a node's
fanouts; in a tree every node has one parent, and the nodes inside a chosen pattern keep an
infinite required time, so this reduces to dp_delay.py's top-down walk over the cover. It
is slower because it visits every node, not only the cover's. Its target_delay option, which
dp_delay.py lacks, trades delay for area, but the Pareto front (run.py delay) already gives
the exact minimum area for every delay in one run.

    python experiments/compare_slack_dp.py            # 5 seeds per size
    python experiments/compare_slack_dp.py --quick    # 2 seeds, fewer sizes

Writes experiments/results/slack_vs_dp.csv and slack_vs_dp.png and prints Markdown tables.
The plot needs matplotlib (https://matplotlib.org).
"""
import statistics
import sys
from pathlib import Path

from common import REPO, evaluate, load, random_tree, trap_tree
from dp_delay import delay_dp_cover
from experiment1 import MAX_ARRIVAL, RESULTS, TREES, scored, table, timed, write_csv
from slack_dp import map_slack_budgeted_dp


def run(path):
    aig, _ = load(path)
    d_cover, t_dp = timed(delay_dp_cover, aig)
    d_area, d_delay = scored(aig, d_cover, "dp_delay.py")
    (s_cover, s_area, s_delay, _), t_slack = timed(map_slack_budgeted_dp, aig)
    if scored(aig, s_cover, "slack_dp.py") != (s_area, s_delay):
        raise SystemExit(f"ERROR slack_dp.py on {path}: reported area/delay differ from its cover")
    return {
        "case": Path(path).stem, "nodes": len(aig.nodes),
        "dp_delay": d_delay, "dp_area": d_area,
        "slack_delay": s_delay, "slack_area": s_area,
        "same_cover": d_cover == s_cover,
        "t_dp_ms": t_dp, "t_slack_ms": t_slack,
        "time_ratio": round(t_slack / t_dp, 2) if t_dp else None,
    }


def trees(quick):
    sizes = [10, 50, 100, 500, 1000] if quick else [10, 25, 50, 100, 250, 500, 1000, 2000]
    trap_sizes = [20, 100, 500] if quick else [20, 40, 100, 250, 500, 1000, 2000]
    seeds = range(2) if quick else range(5)
    TREES.mkdir(exist_ok=True)
    families = {
        f"Random trees, input arrivals in [0, {MAX_ARRIVAL}]":
            [(n, f"rand_{n}_s{s}_arr", lambda n=n, s=s: random_tree(n, seed=s, max_arrival=MAX_ARRIVAL))
             for n in sizes for s in seeds],
        "Trap trees, all arrivals 0":
            [(n, f"trap_{n}_s{s}", lambda n=n, s=s: trap_tree(n, seed=s)) for n in trap_sizes for s in seeds],
        f"Trap trees, input arrivals in [0, {MAX_ARRIVAL}]":
            [(n, f"trap_{n}_s{s}_arr", lambda n=n, s=s: trap_tree(n, seed=s, max_arrival=MAX_ARRIVAL))
             for n in trap_sizes for s in seeds],
    }
    out = {}
    for name, items in families.items():
        groups = {}
        for n, stem, make in items:
            p = TREES / f"{stem}.txt"  # same names and contents as experiment1.py
            p.write_text(make(), encoding="utf-8")
            groups.setdefault(n, []).append(p)
        out[name] = groups
    return out, len(seeds)


def plot(fixed, fams):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
    DP, SLACK = "#f47230", "#f2a600"
    rows = fixed + [r for fam in fams.values() for rs in fam.values() for r in rs]
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5))

    # Left: every tree's area, DP against slack DP. On the diagonal = the same area.
    lo = min(r["dp_area"] for r in rows) * 0.8
    hi = max(r["dp_area"] for r in rows) * 1.25
    left.plot([lo, hi], [lo, hi], color="#bbbbbb", linewidth=1, zorder=1)
    left.scatter([r["dp_area"] for r in rows], [r["slack_area"] for r in rows], s=28,
                 color=SLACK, edgecolor="white", linewidth=0.8, zorder=2)
    same = sum(r["same_cover"] for r in rows)
    left.text(0.04, 0.92, f"same cover on {same} of {len(rows)} trees",
              transform=left.transAxes, fontsize=9, color=TEXT)
    left.set_xscale("log")
    left.set_yscale("log")
    left.set_xlim(lo, hi)
    left.set_ylim(lo, hi)
    left.set_title("Area at the minimum delay, every tree", loc="left", fontsize=11, color=TEXT, pad=22)
    left.text(0, 1.02, "one dot per tree; on the grey line = slack DP and DP have the same area",
              transform=left.transAxes, fontsize=8.5, color=MUTED, va="bottom")
    left.set_xlabel("DP area", color=MUTED)
    left.set_ylabel("slack DP area", color=MUTED)

    # Right: run time on the random trees.
    rand = next(iter(fams.values()))
    sizes = list(rand)
    for key, label, colour, marker in (("t_dp_ms", "DP", DP, "s"), ("t_slack_ms", "Slack DP", SLACK, "D")):
        ys = [statistics.mean(r[key] for r in rand[n]) for n in sizes]
        right.plot(sizes, ys, color=colour, linewidth=2, marker=marker, markersize=6,
                   markeredgecolor="white", markeredgewidth=1, label=label)
        right.annotate(label, (sizes[-1], ys[-1]), xytext=(6, 0), textcoords="offset points",
                       va="center", fontsize=9, color=TEXT)
    right.set_xscale("log")
    right.set_yscale("log")
    right.legend(frameon=False, loc="upper left")
    right.set_title("Covering time, random trees", loc="left", fontsize=11, color=TEXT, pad=22)
    right.text(0, 1.02, "best of 5 runs, mean over seeds; parsing and matching not timed",
               transform=right.transAxes, fontsize=8.5, color=MUTED, va="bottom")
    right.set_xlabel("subject nodes", color=MUTED)
    right.set_ylabel("time (ms)", color=MUTED)

    for ax in (left, right):
        ax.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#bbbbbb")
        ax.tick_params(colors=MUTED)
    fig.text(0.01, 0.01, "Delay mode, target = minimum delay. Fixed, random and trap trees "
             "(experiment 1's trees).", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 0.96, 1), w_pad=4)
    out = RESULTS / "slack_vs_dp.png"
    fig.savefig(out, dpi=200)
    return out


def main():
    quick = "--quick" in sys.argv
    RESULTS.mkdir(exist_ok=True)
    families, n_seeds = trees(quick)
    fixed_paths = sorted((REPO / "tests/cover/visible").glob("*.txt")) + sorted((REPO / "tests/my_tests").glob("*.txt"))

    fixed = [run(p) for p in fixed_paths]
    fams = {name: {n: [run(p) for p in ps] for n, ps in fam.items()} for name, fam in families.items()}
    rows = fixed + [r for fam in fams.values() for rs in fam.values() for r in rs]
    out_csv = write_csv("slack_vs_dp.csv", rows)

    header = ["DP (delay / area)", "slack DP (delay / area)", "same cover", "DP ms", "slack DP ms",
              "slack DP time / DP time"]
    print("# Slack-budgeted DP vs. one-value-per-node DP (delay mode, target = minimum delay)\n")
    print("## Fixed trees\n")
    table(["case", "nodes"] + header,
          [[r["case"], r["nodes"], f"{r['dp_delay']} / {r['dp_area']}",
            f"{r['slack_delay']} / {r['slack_area']}", "yes" if r["same_cover"] else "NO",
            r["t_dp_ms"], r["t_slack_ms"], r["time_ratio"]] for r in fixed])
    for name, fam in fams.items():
        print(f"## {name} (mean over {n_seeds} seeds)\n")
        out = []
        for rs in fam.values():
            m = lambda k: statistics.mean(r[k] for r in rs)  # noqa: E731
            out.append([rs[0]["nodes"], f"{m('dp_delay'):.1f} / {m('dp_area'):.1f}",
                        f"{m('slack_delay'):.1f} / {m('slack_area'):.1f}",
                        f"{sum(r['same_cover'] for r in rs)} / {len(rs)}",
                        f"{m('t_dp_ms'):.3f}", f"{m('t_slack_ms'):.3f}", f"{m('time_ratio'):.2f}"])
        table(["nodes"] + header, out)

    same = sum(r["same_cover"] for r in rows)
    print(f"Same cover on {same} of {len(rows)} trees. "
          f"Slack DP takes {statistics.mean(r['time_ratio'] for r in rows):.2f} times DP's time on average.")
    differ = [r["case"] for r in rows if not r["same_cover"]]
    if differ:
        print("Covers differ on: " + ", ".join(differ))
    print(f"wrote {out_csv.relative_to(REPO)} and {plot(fixed, fams).relative_to(REPO)}")


if __name__ == "__main__":
    main()
