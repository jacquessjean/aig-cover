"""Plots for experiment 1, from experiments/results/exp1_area.csv and exp1_delay.csv.

Run experiment1.py first, then:

    python experiments/plot_exp1.py

Writes six PNGs, each with two graphs: area mode on the left, delay mode on the right.
One set is for the random trees, one for the trap trees (mean over seeds; the fixed trees
are in the tables):

    exp1_{random,trap}_area.png      % more area than the baseline
    exp1_{random,trap}_delay.png     % later root arrival than the baseline
    exp1_{random,trap}_runtime.png   covering time against tree size, log-log

Every gap panel measures a method against the best result of that
panel, named in its subtitle and y-axis:

    area mode, area      100 * (area - minimum area) / minimum area
                         (the minimum area is what DP and Pareto both reach)
    area mode, delay     100 * (root arrival - Pareto's root arrival) / Pareto's
                         (DP and Pareto have the same, minimum area; Pareto then
                         takes the fastest such cover)
    delay mode, delay    100 * (root arrival - minimum root arrival) / minimum
    delay mode, area     100 * (area - Pareto's area) / Pareto's area
                         (Pareto = run.py delay: the exact minimum area among the
                         covers with the minimum delay, which all three methods reach)

Needs matplotlib (https://matplotlib.org), which run.py does not use.
"""
import csv
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"

# Fixed order: each method keeps its colour and marker in every panel.
METHODS = [  # (column prefix, label, colour, marker)
    ("greedy", "Greedy", "#257de0", "o"),
    ("dp", "DP", "#f47230", "s"),
    ("pareto", "Pareto", "#00b894", "^"),
]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def by_size(name, case_regex):
    """{nodes: [row, ...]} for the rows of one CSV whose case matches case_regex."""
    groups = defaultdict(list)
    with (RESULTS / name).open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if re.fullmatch(case_regex, row["case"]):
                groups[int(row["nodes"])].append(row)
    return dict(sorted(groups.items()))


def mean(rows, key):
    return statistics.mean(float(r[key]) for r in rows)


def pct_over_pareto(rows, method, metric):
    """Mean over rows of 100 * (method's metric - Pareto's metric) / Pareto's metric."""
    return statistics.mean(100 * (float(r[f"{method}_{metric}"]) - float(r[f"pareto_{metric}"]))
                           / float(r[f"pareto_{metric}"]) for r in rows)


def style(ax, title, subtitle, ylabel):
    ax.set_title(title, loc="left", fontsize=11, color=TEXT, pad=22)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=8.5, color=MUTED, va="bottom")
    ax.set_xlabel("subject nodes", color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.set_xscale("log")
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)


def lines(ax, sizes, series):
    """series: [(label, colour, marker, ys)]. Direct label at each line's end; lines
    that end at nearly the same value share one label ("DP, Pareto")."""
    for label, colour, marker, ys in series:
        ax.plot(sizes, ys, color=colour, linewidth=2, marker=marker, markersize=6,
                markeredgecolor="white", markeredgewidth=1, label=label)
    # Group end points closer than 4% of the axis span (log axes: of the log span).
    log = ax.get_yscale() == "log"
    pos = lambda y: math.log10(y) if log else y  # noqa: E731
    lo, hi = ax.get_ylim()
    tol = 0.04 * (pos(hi) - pos(lo))
    groups = []  # [[y, [labels]]]
    for label, _, _, ys in sorted(series, key=lambda t: t[3][-1]):
        if groups and pos(ys[-1]) - pos(groups[-1][0]) < tol:
            groups[-1][1].append(label)
        else:
            groups.append([ys[-1], [label]])
    for y, labels in groups:
        ax.annotate(", ".join(labels), (sizes[-1], y), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=TEXT)


def gap_panel(ax, data, methods, metric, title, subtitle, ylabel):
    sizes = list(data)
    style(ax, title, subtitle, ylabel)
    lines(ax, sizes, [(label, c, m, [pct_over_pareto(data[n], key, metric) for n in sizes])
                      for key, label, c, m in METHODS if key in methods])


# Tree families: (name for files and titles, area-mode case regex, delay-mode case regex,
# note under the figure).
FAMILIES = [
    ("random", r"rand_\d+_s\d+", r"rand_\d+_s\d+_arr",
     "Random trees (common.random_tree), mean over 5 seeds per size. "
     "Delay mode uses copies with input arrivals in [0, 6]."),
    ("trap", r"trap_\d+_s\d+", r"trap_\d+_s\d+",
     "Trap trees (common.trap_tree), all input arrivals 0: built so that DP's "
     "delay-mode area estimate is wrong at every motif copy."),
]
ALL = tuple(key for key, *_ in METHODS)


def has(data, column):
    """True if the rows of this panel have the column (some columns exist in one mode only)."""
    return column in next(iter(data.values()))[0]


def figure(name, note, panels, log_y=False):
    """One PNG, area mode on the left and delay mode on the right.
    panels: two (data, (title, subtitle, ylabel), series) where series(data, sizes)
    gives the lines to draw."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=log_y)
    for ax, (data, (title, subtitle, ylabel), series) in zip(axes, panels):
        style(ax, title, subtitle, ylabel)
        if log_y:
            ax.set_yscale("log")
        sizes = list(data)
        drawn = series(data, sizes)
        if all(y == 0 for *_, ys in drawn for y in ys):
            # Every method ties the baseline: show a normal 0-5% range, not a +-0.04 zoom.
            ax.set_ylim(-0.25, 5)
            ax.text(0.5, 0.5, "all methods reach the baseline: 0% at every size",
                    transform=ax.transAxes, ha="center", fontsize=9, color=MUTED)
        lines(ax, sizes, drawn)
    # The legend goes on the graph with the most methods.
    max(axes, key=lambda ax: len(ax.get_lines())).legend(frameon=False, loc="best")
    fig.text(0.01, 0.01, note, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 0.96, 1), w_pad=4)
    out = RESULTS / f"exp1_{name}.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


def gaps(metric, methods=ALL):
    return lambda data, sizes: [(label, c, m, [pct_over_pareto(data[n], key, metric) for n in sizes])
                                for key, label, c, m in METHODS
                                if key in methods and has(data, f"{key}_{metric}")]


def times(data, sizes):
    return [(label, c, m, [mean(data[n], f"t_{key}_ms") for n in sizes])
            for key, label, c, m in METHODS if has(data, f"t_{key}_ms")]


def plot_family(family, area_regex, delay_regex, note):
    area = by_size("exp1_area.csv", area_regex)
    delay = by_size("exp1_delay.csv", delay_regex)
    trees = f"{family} trees"
    yield figure(f"{family}_area", note, [
        (area, (f"Area mode, {trees}: area",
                "baseline: the minimum area (DP and Pareto both reach it)",
                "% more area than the minimum"), gaps("area")),
        (delay, (f"Delay mode, {trees}: area",
                 "baseline: Pareto (run.py delay), the minimum area at the minimum delay",
                 "% more area than Pareto"), gaps("area")),
    ])
    yield figure(f"{family}_delay", note, [
        (area, (f"Area mode, {trees}: root arrival",
                "baseline: Pareto, the fastest cover of minimum area (greedy: more area)",
                "% later root arrival than Pareto"), gaps("delay")),
        (delay, (f"Delay mode, {trees}: root arrival",
                 "baseline: Pareto (run.py delay), the minimum delay",
                 "% later root arrival than Pareto"), gaps("delay")),
    ])
    yield figure(f"{family}_runtime", note + " Parsing and matching are not timed.", [
        (area, (f"Area mode, {trees}: covering time", "best of 5 runs", "time (ms)"), times),
        (delay, (f"Delay mode, {trees}: covering time", "best of 5 runs", "time (ms)"), times),
    ], log_y=True)


def main():
    for old in ("exp1_quality.png", "exp1_runtime.png"):  # earlier layout
        (RESULTS / old).unlink(missing_ok=True)
    for family in FAMILIES:
        for out in plot_family(*family):
            print(f"wrote {out}")


if __name__ == "__main__":
    main()
