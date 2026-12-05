"""Pareto-front tree covering (exact in both modes).

Every node keeps its Pareto front: the set of (area, arrival) pairs of covers of its
subtree such that no other cover is both smaller and not slower. A primary input's
front is the single point (0, its arrival).

Combining fronts at a match without enumerating every combination: a Pareto-optimal
cover through a match has some critical input delay d, and then each input should use
its smallest-area point with arrival <= d. So for every arrival d that appears in an
input front, take that min-area point per input; this gives at most (sum of the
input front sizes) candidates per match. The candidates of all matches are pruned to
the node's front.

Root choice:
    area mode   minimum area, ties broken by smaller arrival
    delay mode  minimum arrival, ties broken by smaller area

    python experiments/pareto.py FILE            # area mode (map), with DELAY too
    python experiments/pareto.py delay FILE      # delay mode
"""
import bisect
import sys

from common import evaluate, format_cover, load, masks


def _prune(candidates):
    """Pareto front of (area, delay, pattern, inputs, choice) tuples.

    Returned sorted by delay ascending, so area is strictly descending.
    Ties (same area and delay) keep the smaller pattern name.
    """
    candidates.sort(key=lambda c: (c[1], c[0], c[2]))
    front = []
    for c in candidates:
        if not front or c[0] < front[-1][0]:
            front.append(c)
    return front


def pareto_fronts(aig):
    """Bottom-up: node -> Pareto front (list of (area, delay, pattern, inputs, choice)).

    choice[k] is the index of the point used in the front of inputs[k].
    """
    fronts = {}
    delays = {}  # node -> delays of its front, ascending (for bisect)
    for i in aig.inputs:
        fronts[i] = [(0, aig.arrival_times.get(i, 0), None, None, None)]
        delays[i] = [fronts[i][0][1]]

    for node in aig.nodes:  # post-order: children first
        candidates = []
        for pattern, inputs in aig.matches[node]:
            cell_area, cell_delay = masks[pattern]["area"], masks[pattern]["delay"]
            thresholds = sorted({d for s in inputs for d in delays[s]})
            for d in thresholds:
                choice = []
                for s in inputs:
                    k = bisect.bisect_right(delays[s], d) - 1  # min-area point with delay <= d
                    if k < 0:
                        break
                    choice.append(k)
                else:
                    pts = [fronts[s][k] for s, k in zip(inputs, choice)]
                    area = cell_area + sum(p[0] for p in pts)
                    delay = cell_delay + max(p[1] for p in pts)
                    candidates.append((area, delay, pattern, inputs, tuple(choice)))
        fronts[node] = _prune(candidates)
        delays[node] = [p[1] for p in fronts[node]]
    return fronts


def pareto_cover(aig, mode="map", fronts=None):
    """Cover chosen from the root's front. mode is "map" (area) or "delay"."""
    if fronts is None:
        fronts = pareto_fronts(aig)
    root_front = fronts[aig.root]
    if mode == "map":
        k = min(range(len(root_front)), key=lambda j: (root_front[j][0], root_front[j][1]))
    else:
        k = 0  # sorted by delay ascending, and the smallest area at that delay

    cover = {}
    stack = [(aig.root, k)]
    while stack:
        node, k = stack.pop()
        _, _, pattern, inputs, choice = fronts[node][k]
        cover[node] = (pattern, inputs)
        for s, j in zip(inputs, choice):
            if s not in aig.inputs:
                stack.append((s, j))
    return cover


def front_sizes(aig, fronts):
    sizes = [len(fronts[n]) for n in aig.nodes]
    return sum(sizes) / len(sizes), max(sizes)


def main():
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[1] not in ("map", "delay")):
        raise SystemExit("usage: python experiments/pareto.py [map|delay] FILE")
    mode, path = ("map", sys.argv[1]) if len(sys.argv) == 2 else sys.argv[1:]
    aig, _ = load(path)
    cover = pareto_cover(aig, mode)
    area, delay = evaluate(aig, cover)
    print(format_cover(cover, area, delay))


if __name__ == "__main__":
    main()
