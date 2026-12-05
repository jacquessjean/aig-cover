"""Two-pass slack-budgeted DP with area recovery (delay mode).

    map_slack_budgeted_dp(aig, library=masks, target_delay=None)
        -> (cover, total_area, final_delay, elapsed_seconds)

Stage 1, forward min-delay DP (topological order, inputs to root). Every node n gets
    t_arr[n] = min over matches g of  max(t_arr[u] + delay(g)) over g's inputs u
and selected_match[n] = the fastest match (ties: smaller cell area, then name).
d_min = t_arr[root]; d_target = d_min, or max(target_delay, d_min) when a target is given.

Stages 2 and 3, slack budgeting and area recovery (reverse topological order). t_req is
inf everywhere except t_req[root] = d_target. Each node n keeps the matches whose
earliest output arrival (from Stage 1's t_arr) meets t_req[n], and takes the one with the
smallest area, measured as in the area-mode DP: cell area + the minimum area of each input
subtree (in a tree, area flow equals this exact subtree area). Then every input u of the
chosen match gets t_req[u] = min(t_req[u], t_req[n] - delay(g)).

Nodes that end up inside a pattern keep t_req = inf, so their own choices only push inf
down and change nothing; the result is the same as walking the cover top-down. Every
choice keeps its inputs legal (t_req[u] >= t_arr[u]), so the fallback to Stage 1's match is
never needed in practice, but it is kept as the specification asks.

Stage 4 rebuilds the cover from the root and checks its root arrival against d_target.

The library has one delay per cell, so delay(g, pin) is the cell delay for every pin. The
subject graph is a tree with one root (the only primary output), so no gate is shared.

With target_delay=None this makes the same choices as dp_delay.py (one value per node plus
top-down recovery). A target above d_min lets it trade delay for area.

    python experiments/slack_dp.py FILE [TARGET_DELAY]
"""
import math
import sys
import time

from common import check_cover, evaluate, format_cover, load, masks

EPS = 1e-9


def map_slack_budgeted_dp(aig, library=masks, target_delay=None):
    t0 = time.perf_counter()
    nodes = aig.nodes  # post-order: children before parents (topological)

    # ---- Stage 1: forward min-delay DP -------------------------------------
    t_arr = {i: float(aig.arrival_times.get(i, 0)) for i in aig.inputs}
    min_area = {i: 0 for i in aig.inputs}  # area-mode DP metric, for Stage 3
    selected = {}
    for n in nodes:
        best, best_key, area_n = None, None, None
        for pattern, inputs in aig.matches[n]:
            cell = library[pattern]
            arr = max(t_arr[u] + cell["delay"] for u in inputs)
            key = (arr, cell["area"], pattern)
            if best_key is None or key < best_key:
                best, best_key = (pattern, inputs), key
            a = cell["area"] + sum(min_area[u] for u in inputs)
            area_n = a if area_n is None else min(area_n, a)
        t_arr[n], selected[n], min_area[n] = best_key[0], best, area_n

    d_min = t_arr[aig.root]
    d_target = d_min if target_delay is None else max(target_delay, d_min)

    # ---- Stages 2 and 3: slack budgeting and area recovery -----------------
    t_req = dict.fromkeys(nodes, math.inf)
    t_req[aig.root] = d_target
    for n in reversed(nodes):  # parents before children
        legal = []
        for pattern, inputs in aig.matches[n]:
            cell = library[pattern]
            arr = max(t_arr[u] + cell["delay"] for u in inputs)
            if arr <= t_req[n] + EPS:
                area = cell["area"] + sum(min_area[u] for u in inputs)
                legal.append((area, arr, pattern, inputs))
        if legal:
            _, _, pattern, inputs = min(legal, key=lambda c: c[:3])
            selected[n] = (pattern, inputs)
        pattern, inputs = selected[n]
        for u in inputs:
            if u in t_req:  # primary inputs need no required time
                t_req[u] = min(t_req[u], t_req[n] - library[pattern]["delay"])

    # ---- Stage 4: rebuild from the root and verify -------------------------
    cover = {}
    stack = [aig.root]
    while stack:
        n = stack.pop()
        if n in cover:
            continue
        cover[n] = selected[n]
        stack += [u for u in selected[n][1] if u not in aig.inputs]
    total_area, final_delay = evaluate(aig, cover)
    elapsed = time.perf_counter() - t0
    if final_delay > d_target + 1e-6:
        raise AssertionError(f"slack DP missed its target: delay {final_delay} > {d_target}")
    return cover, total_area, final_delay, elapsed


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: python experiments/slack_dp.py FILE [TARGET_DELAY]")
    aig, _ = load(sys.argv[1])
    target = float(sys.argv[2]) if len(sys.argv) == 3 else None
    cover, area, delay, _ = map_slack_budgeted_dp(aig, target_delay=target)
    check_cover(aig, cover)
    print(format_cover(cover, area, delay))


if __name__ == "__main__":
    main()
