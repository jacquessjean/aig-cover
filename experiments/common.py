"""Shared helpers for the experiments.

The experiments reuse the parser and matcher from src/cover.py unchanged, so every
covering method sees exactly the same subject tree and the same pattern matches.
"""
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from src.cover import AIG, masks  # noqa: E402

# Subject nodes each pattern covers (its INV and AND2 nodes), used by greedy.
PATTERN_SIZE = {
    "INV": 1, "AND2": 1, "NAND2": 2, "NOR2": 3, "NAND3": 3,
    "AOI21": 4, "OAI21": 5, "XNOR2": 7, "XOR2": 8,
}


def load(path):
    """Parse and match a subject tree without running either DP.

    Returns the AIG object and the time spent on parse + match (seconds).
    """
    t0 = time.perf_counter()
    aig = AIG.__new__(AIG)
    aig.fileName = str(path)
    aig.root = None
    aig.nodes = []
    aig.inputs = []
    aig.graph = {}
    aig.arrival_times = {}
    aig.parse()
    aig.matches = aig.match_graph()
    return aig, time.perf_counter() - t0


def evaluate(aig, cover):
    """Area and root arrival of a cover.

    cover maps each covered subject node (a pattern root) to (pattern, inputs).
    """
    area = sum(masks[p]["area"] for p, _ in cover.values())
    arrival = {}
    # Children of a pattern root are later in a top-down order, so walk bottom-up:
    # self.nodes is a post-order (children before parents).
    for node in aig.nodes:
        if node not in cover:
            continue
        pattern, inputs = cover[node]
        latest = 0
        for s in inputs:
            latest = max(latest, arrival[s] if s in cover else aig.arrival_times.get(s, 0))
        arrival[node] = masks[pattern]["delay"] + latest
    return area, arrival[aig.root]


def check_cover(aig, cover):
    """Raise ValueError unless cover is a legal cover of the whole tree.

    Every entry must be one of the node's matches, every subject node under the root
    must be covered by exactly one pattern, and every pattern input that is a subject
    node must itself be a pattern root of the cover.
    """
    owner = {}
    stack = [aig.root]
    while stack:
        node = stack.pop()
        if node not in cover:
            raise ValueError(f"{node} is a pattern input but has no cover")
        pattern, inputs = cover[node]
        if (pattern, inputs) not in aig.matches[node]:
            raise ValueError(f"{pattern} {inputs} is not a match at {node}")
        pins = set(inputs)
        inner = [node]
        while inner:  # the subject nodes this pattern covers: walk down to its pins
            n = inner.pop()
            if n in owner:
                raise ValueError(f"{n} is covered by both {owner[n]} and {node}")
            owner[n] = node
            inner += [c for c in aig.graph[n] if c not in pins and c not in aig.inputs]
        stack += [s for s in pins if s not in aig.inputs]
    extra = [n for n in cover if owner.get(n) != n]
    if extra:
        raise ValueError(f"cover has patterns that are not used: {sorted(extra)}")
    missing = set(aig.nodes) - set(owner)
    if missing:
        raise ValueError(f"nodes left uncovered: {sorted(missing)}")


def cover_from_path(aig, path):
    """Rebuild a cover {node: (pattern, inputs)} from a [[pattern, node], ...] path
    as returned by dp_area / dp_delay.

    A node can have several matches of the same pattern (NAND3, AOI21, ...). In a tree
    exactly one of them has every non-input pin on another pattern root of the cover.
    """
    roots = {node for _, node in path}
    cover = {}
    for pattern, node in path:
        options = [ins for p, ins in aig.matches[node]
                   if p == pattern and all(s in roots or s in aig.inputs for s in ins)]
        if not options:
            raise ValueError(f"{pattern} at {node} does not match the rest of the cover")
        cover[node] = (pattern, options[0])
    return cover


def format_cover(cover, area, delay=None):
    lines = []
    if delay is not None:
        lines.append(f"DELAY {delay}")
    lines.append(f"AREA {area}")
    lines += sorted(f"{p} {node}" for node, (p, _) in cover.items())
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Random subject trees
# --------------------------------------------------------------------------

def _xor_gadget(new, a, b, xnor):
    """XOR2 (8 nodes) or XNOR2 (7 nodes) over primary inputs a and b.

    Returns the gadget's root name; `new(type, children)` creates a node.
    """
    left = new("INV", [new("AND2", [a, new("INV", [b])])])
    right = new("INV", [new("AND2", [new("INV", [a]), b])])
    top = new("AND2", [left, right])
    return top if xnor else new("INV", [top])


# Nodes in the DP trap motif below (8 for the XOR2 side, 10 for the rest).
TRAP_SIZE = 18


def _trap(new, a, b):
    """The motif where one-value-per-node delay DP (dp_delay.py) loses area.

        AND2( XOR2(a,b),  INV(AND2( INV(AND2(INV c, INV d)),  INV(AND2(AND2(f,g), h)) )) )

    a and b are primary inputs; c, d, f, g, h are left open for the caller to fill.
    One copy alone: dp_delay.py gives area 26, the exact minimum is 21, both at delay 5.
    At the top AND2 the delay DP compares AND2(XOR2, NAND2(...)) against
    AOI21(XNOR2, ., NAND3), using each input's minimum area. The c/d branch is cheapest
    as INV over NOR2 (area 5, delay 3), but under the AND2 it must arrive a level earlier
    and pays for NAND2 over two INVs (area 7, delay 2). The DP's estimate does not see
    that, so it can take the AND2 side; the AOI21 side leaves the slow, small cover legal.
    Returns the motif's root and the five slots to fill, as (holder, index) pairs.
    """
    xor = _xor_gadget(new, a, b, xnor=False)
    n9, n10 = [None], [None]
    n9_name, n10_name = new("INV", n9), new("INV", n10)
    n12 = new("INV", [new("AND2", [n9_name, n10_name])])
    n13 = [None, None]
    n14 = [new("AND2", n13), None]
    n15 = new("INV", [new("AND2", n14)])
    root = new("AND2", [xor, new("INV", [new("AND2", [n12, n15])])])
    return root, [(n9, 0), (n10, 0), (n13, 0), (n13, 1), (n14, 1)]


def random_tree(n_nodes, n_inputs=8, p_inv=0.4, p_xor=0.08, max_arrival=0, seed=0):
    """Text of a random subject tree with exactly n_nodes AND2/INV nodes.

    p_inv     chance a node is an INV (otherwise AND2)
    p_xor     chance an AND2 child is an XOR2/XNOR2 gadget on two primary inputs
    max_arrival  if > 0, every input gets a random arrival in [0, max_arrival]
    """
    rng = random.Random(seed)
    inputs = [f"i{k}" for k in range(n_inputs)]
    nodes = []  # (name, type, children)

    def new(kind, children):
        name = f"n{len(nodes)}"
        nodes.append((name, kind, children))
        return name

    def leaf():
        return rng.choice(inputs)

    # Iterative build: each job fills slot `index` of a parent's child list with a
    # subtree of `budget` nodes (budget 0 means a primary input).
    root_holder = [None]
    jobs = [(root_holder, 0, n_nodes)]
    while jobs:
        holder, index, budget = jobs.pop()
        if budget == 0:
            holder[index] = leaf()
            continue
        if budget >= 9 and rng.random() < p_xor:
            # AND2 with one XOR/XNOR gadget child and the rest on the other side.
            xnor = rng.random() < 0.5
            size = 7 if xnor else 8
            a, b = rng.sample(inputs, 2)
            children = [_xor_gadget(new, a, b, xnor), None]
            if rng.random() < 0.5:
                children.reverse()
            holder[index] = new("AND2", children)
            jobs.append((children, children.index(None), budget - 1 - size))
            continue
        if rng.random() < p_inv:
            children = [None]
            holder[index] = new("INV", children)
            jobs.append((children, 0, budget - 1))
        else:
            children = [None, None]
            holder[index] = new("AND2", children)
            left = rng.randint(0, budget - 1)
            jobs.append((children, 0, left))
            jobs.append((children, 1, budget - 1 - left))

    lines = [f"# random tree: {n_nodes} nodes, seed {seed}", ".inputs " + " ".join(inputs)]
    if max_arrival > 0:
        for i in inputs:
            lines.append(f".arrival {i} {rng.randint(0, max_arrival)}")
    for name, kind, children in nodes:
        lines.append(f".node {name} {kind} {' '.join(children)}")
    lines.append(f".root {root_holder[0]}")
    return "\n".join(lines) + "\n"


def clean_tree(n_nodes, p_inv=0.4, p_xor=0.08, seed=0):
    """Text of a read-once random tree with exactly n_nodes AND2/INV nodes.

    Like random_tree, but every leaf is a new primary input (an XOR2/XNOR2 gadget gets its
    own new pair) and no INV sits directly on an INV. So the tree has no x AND NOT x, no
    constant function, no two identical subtrees and no double inversion: nothing that
    ABC's strash or dch can simplify or share. What differs between a tree cover and ABC
    on it is only the matching (structural vs. Boolean, with free polarity).
    """
    rng = random.Random(seed)
    inputs = []
    nodes = []

    def new(kind, children):
        name = f"n{len(nodes)}"
        nodes.append((name, kind, children))
        return name

    def fresh():
        inputs.append(f"i{len(inputs)}")
        return inputs[-1]

    root_holder = [None]
    jobs = [(root_holder, 0, n_nodes, False)]  # (holder, index, budget, parent is INV)
    while jobs:
        holder, index, budget, under_inv = jobs.pop()
        if budget == 0:
            holder[index] = fresh()
            continue
        if budget >= 9 and rng.random() < p_xor:
            xnor = rng.random() < 0.5
            size = 7 if xnor else 8
            children = [_xor_gadget(new, fresh(), fresh(), xnor), None]
            if rng.random() < 0.5:
                children.reverse()
            holder[index] = new("AND2", children)
            jobs.append((children, children.index(None), budget - 1 - size, False))
            continue
        if not under_inv and rng.random() < p_inv:
            children = [None]
            holder[index] = new("INV", children)
            jobs.append((children, 0, budget - 1, True))
        else:
            children = [None, None]
            holder[index] = new("AND2", children)
            left = rng.randint(0, budget - 1)
            jobs.append((children, 0, left, False))
            jobs.append((children, 1, budget - 1 - left, False))

    lines = [f"# read-once random tree: {n_nodes} nodes, seed {seed}",
             ".inputs " + " ".join(inputs)]
    for name, kind, children in nodes:
        lines.append(f".node {name} {kind} {' '.join(children)}")
    lines.append(f".root {root_holder[0]}")
    return "\n".join(lines) + "\n"


def trap_tree(n_nodes, n_inputs=8, max_arrival=0, seed=0):
    """Text of a tree built to show where dp_delay.py loses area: about n_nodes nodes.

    k = round(n_nodes / 20) copies of the trap motif (_trap) on random primary inputs,
    joined by a balanced tree of INV(AND2) nodes, so every copy reaches the root at the
    same time and every copy is on a critical path. The tree has exactly 20k - 2 nodes
    (each copy 18, each of the k - 1 joins 2). With max_arrival > 0 the inputs get
    random arrivals, which takes most copies off the critical path again.
    """
    rng = random.Random(seed)
    inputs = [f"i{k}" for k in range(n_inputs)]
    copies = max(1, round(n_nodes / (TRAP_SIZE + 2)))
    nodes = []

    def new(kind, children):
        name = f"n{len(nodes)}"
        nodes.append((name, kind, children))
        return name

    level = []
    for _ in range(copies):
        root, slots = _trap(new, *rng.sample(inputs, 2))
        for holder, index in slots:
            holder[index] = rng.choice(inputs)
        level.append(root)
    while len(level) > 1:
        joined = [new("INV", [new("AND2", level[k:k + 2])]) for k in range(0, len(level) - 1, 2)]
        if len(level) % 2:
            joined.append(level[-1])
        level = joined

    lines = [f"# trap tree: {copies} trap copies, seed {seed}", ".inputs " + " ".join(inputs)]
    if max_arrival > 0:
        for i in inputs:
            lines.append(f".arrival {i} {rng.randint(0, max_arrival)}")
    for name, kind, children in nodes:
        lines.append(f".node {name} {kind} {' '.join(children)}")
    lines.append(f".root {level[0]}")
    return "\n".join(lines) + "\n"
