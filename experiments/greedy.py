"""Greedy tree covering, two variants.

map mode, largest matching pattern first: top-down from the root, each node that needs a cover takes the matching pattern that
covers the most subject nodes (ties: smaller area, then smaller delay, then name). The
pattern's inputs that are subject nodes are then covered the same way. One pass, no
cost tables, so it is linear in the number of nodes times the number of matches per node.

delay mode, fastest cover at every node: see fastest_cover().

    python experiments/greedy.py FILE            # largest-first cover (map), with DELAY too
    python experiments/greedy.py delay FILE      # fastest-per-node cover
"""
import sys

from common import PATTERN_SIZE, evaluate, format_cover, load, masks


def greedy_key(match):
    pattern, _ = match
    return (-PATTERN_SIZE[pattern], masks[pattern]["area"], masks[pattern]["delay"], pattern)


def greedy_cover(aig):
    cover = {}
    stack = [aig.root]
    while stack:
        node = stack.pop()
        pattern, inputs = min(aig.matches[node], key=greedy_key)
        cover[node] = (pattern, inputs)
        for s in inputs:
            if s not in aig.inputs and s not in cover:
                stack.append(s)
    return cover


def fastest_cover(aig):
    """Timing-mode greedy: keep only the fastest cover at every node.

    Bottom-up, each node keeps one choice: the match with the earliest output
    arrival, ties broken by smaller area, then pattern name. This reaches the minimum
    root arrival (arrival is monotone in the input arrivals), but it has no area
    recovery: nodes off the critical path also get their fastest cover, even when
    a slower, smaller one would not delay the root.
    """
    best = {}  # node -> (arrival, area, pattern, inputs)
    for node in aig.nodes:  # post-order: children first
        candidates = []
        for pattern, inputs in aig.matches[node]:
            arrival, area = 0, masks[pattern]["area"]
            for s in inputs:
                if s in best:
                    arrival = max(arrival, best[s][0])
                    area += best[s][1]
                else:
                    arrival = max(arrival, aig.arrival_times.get(s, 0))
            candidates.append((masks[pattern]["delay"] + arrival, area, pattern, inputs))
        best[node] = min(candidates, key=lambda c: c[:3])

    cover = {}
    stack = [aig.root]
    while stack:
        node = stack.pop()
        _, _, pattern, inputs = best[node]
        cover[node] = (pattern, inputs)
        stack += [s for s in inputs if s in best and s not in cover]
    return cover


def main():
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[1] not in ("map", "delay")):
        raise SystemExit("usage: python experiments/greedy.py [map|delay] FILE")
    mode, path = ("map", sys.argv[1]) if len(sys.argv) == 2 else sys.argv[1:]
    aig, _ = load(path)
    cover = greedy_cover(aig) if mode == "map" else fastest_cover(aig)
    area, delay = evaluate(aig, cover)
    print(format_cover(cover, area, delay))


if __name__ == "__main__":
    main()
