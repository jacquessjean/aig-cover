"""Plots for experiment 2 (our DP vs. ABC), from experiments/results/abc_compare.csv.

Run abc_compare.py first (in WSL/Linux, where ABC is), then:

    python experiments/plot_abc.py

Writes two PNGs, each with a panel for the random, trap and read-once trees (mean over seeds,
x = the generator's size parameter):

    abc_area.png    100 * (area - run.py map area) / run.py map area, per ABC flow
    abc_delay.png   root delay (all inputs at 0): run.py delay against ABC's delay flows

Needs matplotlib (https://matplotlib.org).
"""
import csv
import statistics
from collections import defaultdict

import matplotlib.pyplot as plt

from plot_exp1 import MUTED, RESULTS, TEXT, style

DP_COLOUR = "#f47230"
# Each series: (CSV column, label, look). Curves that coincide stay visible: the baseline is
# drawn thick and pale underneath, ABC on top thinner, dashed and with hollow markers.
AREA = [
    ("abc_map_a", "ABC strash; map -a",
     dict(color="#257de0", marker="o", linestyle="-", linewidth=2, markersize=7)),
    ("abc_amap", "ABC strash; amap",
     dict(color="#00b894", marker="^", linestyle="--", linewidth=2, markersize=10,
          markerfacecolor="white", markeredgewidth=2)),
    ("abc_dch_map", "ABC strash; dch; map",
     dict(color="#8e44ad", marker="D", linestyle="-", linewidth=2, markersize=6)),
]
DELAY = [
    ("dp_delay", "run.py delay",
     dict(color=DP_COLOUR, marker="s", linestyle="-", linewidth=7, markersize=12, alpha=0.45)),
    ("abc_map_delay", "ABC strash; map",
     dict(color="#257de0", marker="o", linestyle="--", linewidth=2, markersize=7,
          markerfacecolor="white", markeredgewidth=2)),
    ("abc_dch_map_delay", "ABC strash; dch; map",
     dict(color="#8e44ad", marker="D", linestyle="-", linewidth=2, markersize=6)),
]


def families():
    """{"random"|"trap"|"clean": {size: [row, ...]}}"""
    out = {"random": defaultdict(list), "trap": defaultdict(list), "clean": defaultdict(list)}
    with (RESULTS / "abc_compare.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["family"] in out:
                out[r["family"]][int(r["case"].split("_")[1])].append(r)
    return {k: dict(sorted(v.items())) for k, v in out.items()}


def mean(rows, fn):
    return statistics.mean(fn(r) for r in rows)


def draw(ax, sizes, series):
    for label, look, ys in series:
        ax.plot(sizes, ys, label=label, **look)


def legend(fig, axes):
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False,
               fontsize=10, labelcolor=TEXT, handlelength=3.5)


def main():
    fams = families()
    titles = {"random": "Random trees", "trap": "Trap trees", "clean": "Read-once trees (no redundancy)"}

    fig, axes = plt.subplots(1, 3, figsize=(17, 5.2))
    for ax, (fam, data) in zip(axes, fams.items()):
        sizes = list(data)
        style(ax, titles[fam], "baseline: minimum tree cover (run.py map = Pareto)",
              "% area vs. run.py map")
        ax.axhline(0, color=DP_COLOUR, linewidth=4, alpha=0.6, label="run.py map (baseline, 0%)")
        draw(ax, sizes, [(label, look, [mean(data[n], lambda r: 100 * (float(r[f"{k}_area"])
                                                                     - float(r["dp_area"]))
                                             / float(r["dp_area"])) for n in sizes])
                         for k, label, look in AREA])
        n_const = sum(int(r["constant"]) for rs in data.values() for r in rs)
        n_all = sum(len(rs) for rs in data.values())
        ax.text(0, -0.25, f"{n_const} of {n_all} trees compute a constant (found by dch)",
                transform=ax.transAxes, ha="left", fontsize=8.5, color=MUTED)
    fig.suptitle("Area: ABC's mappers against our tree-covering DP (same 9 cells)",
                 x=0.01, ha="left", fontsize=13, color=TEXT)
    legend(fig, axes)
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    fig.savefig(RESULTS / "abc_area.png", dpi=160)

    fig, axes = plt.subplots(1, 3, figsize=(17, 5.2))
    for ax, (fam, data) in zip(axes, fams.items()):
        sizes = list(data)
        style(ax, titles[fam], "all input arrivals 0 (ABC's BLIF reader drops arrivals)",
              "root delay (unit delays)")
        draw(ax, sizes, [(label, look, [mean(data[n], lambda r: float(r[k])) for n in sizes])
                         for k, label, look in DELAY])
    axes[1].annotate("run.py delay and ABC map\nare equal at every size",
                     (0.04, 0.93), xycoords="axes fraction", va="top", fontsize=9, color=MUTED)
    fig.suptitle("Delay: ABC's delay mapping against run.py delay",
                 x=0.01, ha="left", fontsize=13, color=TEXT)
    legend(fig, axes)
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    fig.savefig(RESULTS / "abc_delay.png", dpi=160)
    print(f"wrote {RESULTS / 'abc_area.png'} and {RESULTS / 'abc_delay.png'}")


if __name__ == "__main__":
    main()
