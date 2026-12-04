"""Shared helpers for the test suite (test code only; run.py never imports this).

- fresh_repo(): a throwaway copy holding only the files git tracks, as a fresh clone would.
- run_cover(): runs `python run.py ...` in that copy, as the grader does.
- parse_aig() / check_cover(): an independent check that a printed cover is legal, and what
  its area, signature and root arrival are. It does not search for the best cover; the
  expected answers live in tests/golden/cases.json.
"""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADER_TIMEOUT = 120  # seconds per run, from the handout

_fresh = None


def make_fresh_copy(dest):
    if os.environ.get("COVER_TEST_HEAD"):
        subprocess.run(["git", "clone", "-q", REPO, dest], check=True)
        return
    files = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, check=True,
                           capture_output=True, text=True).stdout.split("\0")
    for rel in filter(None, files):
        src = os.path.join(REPO, rel)
        if "__pycache__" in rel or not os.path.isfile(src):
            continue
        dst = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def fresh_repo():
    """One shared fresh copy per test run."""
    global _fresh
    if _fresh is None:
        tmp = tempfile.mkdtemp(prefix="cover_suite_")
        atexit.register(shutil.rmtree, tmp, True)
        _fresh = os.path.join(tmp, "repo")
        os.makedirs(_fresh)
        make_fresh_copy(_fresh)
        shutil.rmtree(os.path.join(_fresh, "tests", "my_tests", "out"), ignore_errors=True)
    return _fresh


def scratch_dir():
    d = os.path.join(os.path.dirname(fresh_repo()), "cases")
    os.makedirs(d, exist_ok=True)
    return d


_n = [0]


def write_case(text, name="case"):
    _n[0] += 1
    path = os.path.join(scratch_dir(), f"{_n[0]:05d}_{name.replace('/', '_')}.txt")
    with open(path, "w", newline="") as f:
        f.write(text)
    return path


class RunResult:
    def __init__(self, rc, out, err, seconds):
        self.rc, self.out, self.err, self.seconds = rc, out, err, seconds
        self.lines = [l.rstrip() for l in out.replace("\r\n", "\n").strip().splitlines()]

    def error_line(self):
        return (self.err.strip().splitlines() or ["(no stderr)"])[-1]


def run_cover(*args, env=None, timeout=GRADER_TIMEOUT):
    e = dict(os.environ)
    if env:
        e.update(env)
    t = time.perf_counter()
    try:
        p = subprocess.run([sys.executable, "run.py", *args], cwd=fresh_repo(), env=e,
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return RunResult(-1, "", f"timeout after {timeout}s", timeout)
    return RunResult(p.returncode, p.stdout, p.stderr, time.perf_counter() - t)


# ------------------------------------------------------------------ input files

def parse_aig(text):
    """Token-based reader of the handout's format; '#' starts a comment anywhere."""
    toks = []
    for line in text.splitlines():
        toks += line.split("#", 1)[0].split()
    inputs, arrival, nodes, root = [], {}, {}, None
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == ".inputs":
            i += 1
            while i < len(toks) and not toks[i].startswith("."):
                inputs.append(toks[i])
                i += 1
        elif t == ".arrival":
            arrival[toks[i + 1]] = int(toks[i + 2])
            i += 3
        elif t == ".node":
            k = 1 if toks[i + 2] == "INV" else 2
            nodes[toks[i + 1]] = (toks[i + 2], toks[i + 3:i + 3 + k])
            i += 3 + k
        elif t == ".root":
            root = toks[i + 1]
            i += 2
        else:
            raise ValueError(f"unexpected token {t!r}")
    return inputs, arrival, nodes, root


# ------------------------------------------------------------------ library and covers

LIBRARY = {  # name: (pattern, area, delay); patterns use the handout's table
    "INV":   (("INV", "a"), 2, 1),
    "NAND2": (("INV", ("AND2", "a", "b")), 3, 1),
    "AND2":  (("AND2", "a", "b"), 4, 2),
    "NOR2":  (("AND2", ("INV", "a"), ("INV", "b")), 3, 2),
    "NAND3": (("INV", ("AND2", ("AND2", "a", "b"), "c")), 4, 2),
    "AOI21": (("AND2", ("INV", "a"), ("INV", ("AND2", "b", "c"))), 4, 2),
    "OAI21": (("INV", ("AND2", ("INV", ("AND2", ("INV", "a"), ("INV", "b"))), "c")), 4, 2),
    "XNOR2": (("AND2", ("INV", ("AND2", "a", ("INV", "b"))), ("INV", ("AND2", ("INV", "a"), "b"))), 8, 3),
    "XOR2":  (("INV", ("AND2", ("INV", ("AND2", "a", ("INV", "b"))),
                       ("INV", ("AND2", ("INV", "a"), "b")))), 8, 3),
}


def _bindings(pat, sig, nodes, bind, inner):
    """Yield (binding, nodes covered inside the pattern) for pattern pat at signal sig."""
    if isinstance(pat, str):
        if pat in bind:
            if bind[pat] == sig:
                yield bind, inner
            return
        yield {**bind, pat: sig}, inner
        return
    if sig not in nodes or nodes[sig][0] != pat[0]:
        return
    inner = inner + (sig,)
    kids = nodes[sig][1]
    if pat[0] == "INV":
        yield from _bindings(pat[1], kids[0], nodes, bind, inner)
    else:
        for x, y in ((kids[0], kids[1]), (kids[1], kids[0])):
            for b1, in1 in _bindings(pat[1], x, nodes, bind, inner):
                yield from _bindings(pat[2], y, nodes, b1, in1)


class CoverError(AssertionError):
    pass


def check_cover(text, out_lines, mode):
    """Check a run.py output against the input tree. Returns a dict with area, delay (if
    printed), and the set of (signature, root arrival) the cover can be read as.
    Raises CoverError on anything the handout forbids."""
    inputs, arrival, nodes, root = parse_aig(text)
    lines = list(out_lines)
    head = ["DELAY", "AREA"] if mode == "delay" else ["AREA"]
    if len(lines) < len(head):
        raise CoverError(f"output too short: {lines}")
    vals = {}
    for want, line in zip(head, lines):
        p = line.split()
        if len(p) != 2 or p[0] != want or not p[1].lstrip("-").isdigit():
            raise CoverError(f"expected '{want} <int>', got {line!r}")
        vals[want] = int(p[1])
    body = lines[len(head):]
    if body != sorted(body):
        raise CoverError("cell lines are not sorted (plain string order)")
    cells = {}
    for line in body:
        p = line.split()
        if len(p) != 2:
            raise CoverError(f"bad cell line {line!r}")
        cell, node = p
        if cell not in LIBRARY:
            raise CoverError(f"unknown cell {cell!r}")
        if node not in nodes:
            raise CoverError(f"line {line!r} names something that is not a node")
        if node in cells:
            raise CoverError(f"node {node} has two cells")
        cells[node] = cell
    area = sum(LIBRARY[c][1] for c in cells.values())
    if area != vals["AREA"]:
        raise CoverError(f"AREA {vals['AREA']} but the listed cells add up to {area}")
    if root not in cells:
        raise CoverError(f"no cell at the root {root}")

    # children before parents, without recursion (trees can be thousands deep)
    order, seen, stack = [], set(), [(root, False)]
    while stack:
        n, done = stack.pop()
        if done:
            order.append(n)
            continue
        if n in seen or n not in nodes:
            continue
        seen.add(n)
        stack.append((n, True))
        for c in nodes[n][1]:
            stack.append((c, False))

    # reads[n]: set of (signature, arrival, covered nodes) for the cover rooted at node n
    reads = {}
    for n in order:
        if n not in cells:
            continue
        cell = cells[n]
        pat, _, delay = LIBRARY[cell]
        got = set()
        for bind, inner in _bindings(pat, n, nodes, {}, ()):
            if any(x in cells for x in inner if x != n):
                continue  # another cell sits inside this pattern: not this reading
            ins = sorted(set(bind.values()))
            if any(x in nodes and x not in cells for x in ins):
                continue  # an input node has no cell of its own
            options = [[(None, arrival.get(x, 0), frozenset())] if x not in nodes else list(reads[x])
                       for x in ins]
            combos = [[]]
            for opt in options:
                combos = [c + [o] for c in combos for o in opt]
            for combo in combos:
                covered = frozenset(inner).union(*(o[2] for o in combo))
                if len(covered) != len(inner) + sum(len(o[2]) for o in combo):
                    continue  # two cells cover the same node
                sig = f"{cell}({','.join(sorted(o[0] for o in combo if o[0] is not None))})"
                at = delay + max(o[1] for o in combo)
                got.add((sig, at, covered))
        reads[n] = got
    full = [r for r in reads.get(root, ()) if r[2] == frozenset(seen)]
    if not full:
        uncovered = sorted(set(seen) - set().union(*(r[2] for r in reads.get(root, ()))) ) \
            if reads.get(root) else []
        hint = f"; e.g. not covered: {uncovered[:3]}" if uncovered else ""
        raise CoverError("the listed cells do not form a legal cover of the tree" + hint)
    return {"area": area, "delay": vals.get("DELAY"), "readings": {(s, a) for s, a, _ in full}}
