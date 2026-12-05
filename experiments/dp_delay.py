"""Delay mode with a normal (one value per node) dynamic program.

Pass 1, bottom-up: each node keeps one number per table:
    arrival[n]  the earliest arrival of any cover of n's subtree
    area[n]     the smallest area of any cover of n's subtree (ignoring delay)
Pass 2, top-down area recovery: the root's required time is arrival[root]. At each
node with required time r, take the match that meets r using the earliest input
arrivals (cell delay + max arrival[input] <= r) and has the smallest estimated area
(cell area + sum of area[input]); its inputs get required time r - cell delay.

The root arrival is always the minimum (the fastest match at every node meets its
required time). The area is a heuristic: area[input] is the input's unconstrained
minimum, which the input may not reach under its required time. Pareto fronts
(pareto.py, or run.py delay) give the exact minimum area at the minimum delay.

    python experiments/dp_delay.py FILE
"""
import sys

from common import evaluate, format_cover, load, masks


def delay_dp_tables(aig):
    arrival = {i: aig.arrival_times.get(i, 0) for i in aig.inputs}
    area = {i: 0 for i in aig.inputs}
    for node in aig.nodes:  # post-order: children first
        best_arrival, best_area = None, None
        for pattern, inputs in aig.matches[node]:
            a = masks[pattern]["delay"] + max(arrival[s] for s in inputs)
            c = masks[pattern]["area"] + sum(area[s] for s in inputs)
            best_arrival = a if best_arrival is None else min(best_arrival, a)
            best_area = c if best_area is None else min(best_area, c)
        arrival[node], area[node] = best_arrival, best_area
    return arrival, area


def delay_dp_cover(aig):
    arrival, area = delay_dp_tables(aig)
    cover = {}
    stack = [(aig.root, arrival[aig.root])]
    while stack:
        node, required = stack.pop()
        feasible = []
        for pattern, inputs in aig.matches[node]:
            d = masks[pattern]["delay"]
            out = d + max(arrival[s] for s in inputs)
            if out <= required:
                est = masks[pattern]["area"] + sum(area[s] for s in inputs)
                feasible.append((est, out, pattern, inputs))
        _, _, pattern, inputs = min(feasible, key=lambda c: c[:3])
        cover[node] = (pattern, inputs)
        for s in inputs:
            if s not in aig.inputs:
                stack.append((s, required - masks[pattern]["delay"]))
    return cover


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python experiments/dp_delay.py FILE")
    aig, _ = load(sys.argv[1])
    cover = delay_dp_cover(aig)
    area, delay = evaluate(aig, cover)
    print(format_cover(cover, area, delay))


if __name__ == "__main__":
    main()
