import os
import sys
from xml.sax.saxutils import escape

if __package__:
    from .cover import AIG, masks
else:
    from cover import AIG, masks

sys.setrecursionlimit(50000)

# Muted, distinct cell palette; every colour carries white text.
COLORS = {
    "INV": "#B4622D", "NAND2": "#2E7D6E", "AND2": "#3F6FA8", "NOR2": "#94700F",
    "NAND3": "#9A4A86", "AOI21": "#5A55A6", "OAI21": "#4F7D32",
    "XNOR2": "#A43F3F", "XOR2": "#6F5843",
}
GREY = "#8A8F98"

BG = "#FAFAFB"
INK = "#1E293B"        # title, primary text
INK_2 = "#475569"      # secondary text
INK_3 = "#64748B"      # muted text
HAIR = "#E2E5EA"       # hairlines
EDGE = "#97A0AD"       # cut-boundary edges

SANS = "'IBM Plex Sans', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "'IBM Plex Mono', 'JetBrains Mono', Consolas, Menlo, monospace"
MONO_W = 0.62          # monospace advance per em, rounded up for safety

ROW = 128              # vertical distance between depths
HULL_PAD = 12          # hull margin around a node circle
GAP_NODE = 20          # min gap between hulls/pills on one depth
GAP_EDGE = 16          # min gap between edges/badges between depths
BADGE_H = 22
BADGE_LIFT = 4         # gap between hull top and badge bottom
BADGE_OFF = 6          # badge inner edge distance from the node's centre line
PI_H = 22
PAD = 48               # canvas padding
HEAD = 112             # space for the title block


class _Subject(AIG):
    """cover.AIG with only its parse() and match_graph(): AIG.__init__ also runs
    both solvers, which draw does not need when it is given a MAPPING."""

    def __init__(self, fileName):
        self.fileName = fileName
        self.root = None
        self.nodes = []
        self.inputs = []
        self.graph = {}
        self.arrival_times = {}
        self.parse()
        self.matches = self.match_graph()


def read_mapping(path):
    """Output of map/delay: optional DELAY d, AREA n, then 'PATTERN node' lines."""
    head, pats = {}, []
    with open(path) as f:
        for line in f:
            t = line.split()
            if len(t) == 2 and t[0] in ("AREA", "DELAY"):
                head[t[0]] = t[1]
            elif len(t) == 2 and t[0] in masks:
                pats.append((t[0], t[1]))
    return head, pats


def covered_nodes(aig, root, leaves):
    """Subject nodes from `root` down to (not including) the pattern's inputs."""
    leaves, seen, stack = set(leaves), [], [root]
    while stack:
        n = stack.pop()
        if n in seen or (n in leaves and n != root):
            continue
        seen.append(n)
        stack += aig.graph[n] or []
    return seen


def assign_covers(aig, pats):
    """For each (pattern, root) pick the match from aig.matches whose inputs are
    primary inputs or roots of other chosen patterns; return its covered nodes."""
    roots = {n for _, n in pats}
    pis = set(aig.inputs)
    instances, cover_of = [], {}
    for pname, rnode in pats:
        cands = [ins for m, ins in aig.matches.get(rnode, []) if m == pname]
        pick = next((c for c in cands
                     if all(s in pis or s in roots for s in c)), None)
        if pick is None and cands:
            pick = cands[0]
        cov = covered_nodes(aig, rnode, pick) if pick is not None else [rnode]
        instances.append((pname, rnode, cov, pick or []))
        for n in cov:
            cover_of.setdefault(n, rnode)
    return instances, cover_of


def node_type(aig, n):
    # Same rule as AIG.print_graph: the parser keeps only the fanins, so one fanin is INV.
    return "INV" if len(aig.graph[n]) == 1 else "AND2"


# ---------------------------------------------------------------- geometry

def mono_w(s, size):
    return len(s) * size * MONO_W


def mix(hex_color, t, base=BG):
    """hex_color blended over base with weight t (opaque result)."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(round(x * t + y * (1 - t)) for x, y in zip(a, b))


def arr_text(t):
    return "(%s)" % t


def badge_parts(pname, arr):
    """Widths of the cell-name badge: name, gap, arrival tag."""
    nw, aw = mono_w(pname, 11), mono_w(arr_text(arr), 11)
    return nw, 10 + nw + 7 + aw + 10


def pi_parts(name, arr):
    """Widths of a primary-input pill: name, gap, arrival tag."""
    nw, aw = mono_w(name, 11.5), mono_w(arr_text(arr), 11.5)
    return nw, max(30.0, 10 + nw + 5 + aw + 10)


def layout(aig, cover_of, pname_of_root, r, arrival):
    """Contour-based tidy tree (Reingold-Tilford style).

    Each depth d owns two contour rows: 2d for the nodes and 2d-1 for whatever
    lies between depth d-1 and d (edges, hull necks, pattern badges).  Sibling
    subtrees are pushed apart until every shared row keeps its gap, so hulls,
    badges and pills never collide.  Each primary-input leaf gets its own id,
    since an input can feed many leaves.

    Returns pos[id] = (x, y, piName or None), edges = [(parent, child_id)],
    badge[root] = (x, y, w) of each pattern badge rectangle."""
    pis = set(aig.inputs)
    R = r + HULL_PAD
    kids, depth, pi_name = {}, {}, {}

    def expand(n, d):
        depth[n] = d
        kids[n] = []
        for k, c in enumerate(aig.graph[n]):
            if c in pis:
                cid = "PI:%s:%d" % (n, k)
                depth[cid], kids[cid], pi_name[cid] = d + 1, [], c
            else:
                cid = c
                expand(c, d + 1)
            kids[n].append(cid)

    expand(aig.root, 0)

    def intra(p, c):
        return c not in pi_name and cover_of.get(p) is not None \
            and cover_of.get(p) == cover_of.get(c)

    def half_w(n):
        if n in pi_name:
            return pi_parts(pi_name[n], arrival[pi_name[n]])[1] / 2
        return R if n in cover_of else r + 6

    def gap(row):
        return GAP_NODE if row % 2 == 0 else GAP_EDGE

    def put(cont, row, lo, hi):
        if row in cont:
            a, b = cont[row]
            cont[row] = (min(a, lo), max(b, hi))
        else:
            cont[row] = (lo, hi)

    rel, side = {}, {aig.root: "C"}

    def build(n):
        d = depth[n]
        cont, offs = {}, []
        ks = kids[n]
        for i, k in enumerate(ks):
            side[k] = "R" if len(ks) == 1 else ("L" if i == 0 else
                                                "R" if i == len(ks) - 1 else "C")
            ck = build(k)
            if not offs:
                off = 0.0
            else:
                off = max(cont[row][1] - ck[row][0] + gap(row)
                          for row in ck if row in cont)
            offs.append(off)
            for row, (a, b) in ck.items():
                put(cont, row, a + off, b + off)
        if ks:
            mid = (offs[0] + offs[-1]) / 2
            cont = {row: (a - mid, b - mid) for row, (a, b) in cont.items()}
            for k, o in zip(ks, offs):
                rel[k] = o - mid
                e = R if intra(n, k) else 4
                put(cont, 2 * d + 1, min(0, o - mid) - e, max(0, o - mid) + e)
        hw = half_w(n)
        put(cont, 2 * d, -hw, hw)
        if n in pname_of_root:
            bw = badge_parts(pname_of_root[n], arrival[n])[1]
            s = side[n]
            lo = BADGE_OFF if s == "R" else -BADGE_OFF - bw if s == "L" else -bw / 2
            put(cont, 2 * d - 1, lo, lo + bw)
        return cont

    build(aig.root)

    pos, edges, badge = {}, [], {}

    def place(n, x):
        y = depth[n] * ROW
        pos[n] = (x, y, pi_name.get(n))
        if n in pname_of_root:
            bw = badge_parts(pname_of_root[n], arrival[n])[1]
            s = side[n]
            bx = x + BADGE_OFF if s == "R" else x - BADGE_OFF - bw if s == "L" else x - bw / 2
            badge[n] = (bx, y - R - BADGE_LIFT - BADGE_H, bw)
        for k in kids[n]:
            edges.append((n, k))
            place(k, x + rel[k])

    place(aig.root, 0.0)
    return pos, edges, badge, intra, half_w


def bez(x0, y0, x1, y1):
    m = (y0 + y1) / 2
    return "M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1f" % (x0, y0, x0, m, x1, m, x1, y1)


# ---------------------------------------------------------------- render

def arrivals(aig, instances):
    """Arrival time at every primary input and every cell output (cell root):
    each cell adds its delay to its latest input."""
    ins_of = {rn: (pn, leaves) for pn, rn, _, leaves in instances}
    memo = {}

    def arr(n):
        if n not in ins_of:
            return aig.arrival_times.get(n, 0)
        if n not in memo:
            pn, leaves = ins_of[n]
            memo[n] = masks[pn]["delay"] + max((arr(l) for l in leaves), default=0)
        return memo[n]

    out = {i: aig.arrival_times.get(i, 0) for i in aig.inputs}
    for rn in ins_of:
        out[rn] = arr(rn)
    return out


def solve(subject_path, mode):
    """Run the solver in `mode` ('map' or 'delay'); return (head, pats) like read_mapping."""
    aig = AIG(subject_path)
    if mode == "delay":
        area, path, delay = aig.delay_mode
        head = {"AREA": str(area), "DELAY": str(delay)}
    else:
        area, path = aig.area_mode
        head = {"AREA": str(area)}
    return head, [(p, n) for p, n in path]


def draw(subject_path, mapping_path=None, mode=None):
    """SVG of the cover.  Give either mapping_path (output of map/delay) or
    mode ('map' or 'delay'), in which case the solver is run here."""
    aig = _Subject(subject_path)
    if mode is not None:
        head, pats = solve(subject_path, mode)
    else:
        head, pats = read_mapping(mapping_path)
        mode = "delay" if "DELAY" in head else "map"
    instances, cover_of = assign_covers(aig, pats)
    pname_of_root = {rn: pn for pn, rn, _, _ in instances}

    r = max(22.0, max(mono_w(n, 11.5) for n in aig.nodes) / 2 + 7)
    R = r + HULL_PAD
    arrival = arrivals(aig, instances)
    pos, edges, badge, intra, half_w = layout(aig, cover_of, pname_of_root, r, arrival)

    # Tree bounding box, then shift it under the title block.
    boxes = []
    for i, (x, y, name) in pos.items():
        hw = half_w(i)
        vh = PI_H / 2 if name is not None else (R if i in cover_of else r)
        boxes.append((x - hw, y - vh, x + hw, y + vh))
    for bx, by, bw in badge.values():
        boxes.append((bx, by, bx + bw, by + BADGE_H))
    minx = min(b[0] for b in boxes)
    miny = min(b[1] for b in boxes)
    maxx = max(b[2] for b in boxes)
    maxy = max(b[3] for b in boxes)
    tree_w, tree_h = maxx - minx, maxy - miny

    def color_of(n):
        return COLORS.get(pname_of_root.get(cover_of.get(n)), GREY)

    area = head.get("AREA", str(sum(masks[p]["area"] for p, _ in pats)))
    delay = head.get("DELAY", str(arrival.get(aig.root, 0)))
    used = sorted({p for p, _ in pats}, key=lambda p: list(COLORS).index(p)
                  if p in COLORS else 99)

    # The tree sits in the horizontal centre of the canvas; the legend card lives in
    # the right margin (never over the tree) and the left margin mirrors it.
    LW, LP, LGAP = 252, 20, 64
    design = os.path.splitext(os.path.basename(subject_path))[0]
    title = design
    sub_parts = ["%s mode" % ("delay" if mode == "delay" else "area"),
                 "total area %s" % area, "delay %s" % delay]
    sub = "   |   ".join(sub_parts)           # width estimate only
    side = PAD + LW + LGAP
    side = max(side, (max(mono_w(title, 20), mono_w(sub, 13.5)) + 2 * PAD - tree_w) / 2)
    tx, ty = side - minx, HEAD - miny
    lx, ly = side + tree_w + LGAP, HEAD

    def xy(i):
        return pos[i][0] + tx, pos[i][1] + ty

    stats = [("Total area", area), ("Delay", delay),
             ("Cells", str(len(pats))), ("Subject nodes", str(len(aig.nodes))),
             ("Primary inputs", str(len(aig.inputs)))]
    LH = 2 * LP + 92 + 24 * (len(used) + len(stats))   # matches the rows drawn below

    W = int(round(2 * side + tree_w))
    H = int(round(max(HEAD + tree_h, ly + LH) + PAD))

    out = []
    w = out.append
    # viewBox only: a browser then scales the picture to fit the window and centres it.
    w('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
      'preserveAspectRatio="xMidYMid meet" font-family="%s">' % (W, H, SANS))
    w('<defs>'
      '<filter id="lift" x="-30%" y="-30%" width="160%" height="170%">'
      '<feDropShadow dx="0" dy="1" stdDeviation="1.4" flood-color="#0F172A" '
      'flood-opacity="0.14"/></filter>'
      '<filter id="card" x="-10%" y="-10%" width="120%" height="125%">'
      '<feDropShadow dx="0" dy="2" stdDeviation="6" flood-color="#0F172A" '
      'flood-opacity="0.07"/></filter>'
      '</defs>')

    # Canvas: off-white with a quiet dot grid (one path of zero-length dots).
    w('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    dots = "".join("M%d %dh.01" % (x, y) for y in range(24, H, 24) for x in range(24, W, 24))
    w('<path d="%s" stroke="#DADEE4" stroke-width="2" stroke-linecap="round"/>' % dots)

    # Title block.
    w('<text x="%.1f" y="%d" font-size="20" font-weight="600" text-anchor="middle" '
      'fill="%s">%s</text>' % (W / 2, 58, INK, escape(title)))
    w('<text x="%.1f" y="%d" font-size="13.5" font-weight="500" text-anchor="middle" '
      'fill="%s">%s</text>' % (W / 2, 82, INK_2,
                                '&#160;&#160;&#183;&#160;&#160;'.join(map(escape, sub_parts))))

    # Cell hulls: one stroked path per cell (node dots + centre-to-centre curves);
    # a wide border stroke under a slightly narrower tinted stroke gives a rounded
    # enclosure that follows the tree instead of a convex blob.
    members = {}
    for n in aig.nodes:
        if n in cover_of:
            members.setdefault(cover_of[n], []).append(n)
    w('<g stroke-linecap="round" stroke-linejoin="round" fill="none">')
    for root_n, ns in members.items():
        col = COLORS.get(pname_of_root.get(root_n), GREY)
        d = []
        for n in ns:
            x, y = xy(n)
            d.append("M%.1f %.1fh0.01" % (x, y))
        for p, c in edges:
            if p in ns and intra(p, c):
                (x0, y0), (x1, y1) = xy(p), xy(c)
                d.append(bez(x0, y0, x1, y1))
        d = "".join(d)
        w('<path d="%s" stroke="%s" stroke-width="%.1f"/>' % (d, mix(col, 0.42), 2 * R + 2.5))
        w('<path d="%s" stroke="%s" stroke-width="%.1f"/>' % (d, mix(col, 0.10), 2 * R))
    w('</g>')

    # Edges: cut boundaries / inputs first (thin, dashed), then in-cell edges.
    def child_top(c):
        x, y = xy(c)
        return x, y - (PI_H / 2 if pos[c][2] is not None else r)

    w('<g fill="none" stroke-linecap="round">')
    ports = []
    for p, c in edges:
        if intra(p, c):
            continue
        x0, y0 = xy(p)
        x1, y1 = child_top(c)
        w('<path d="%s" stroke="%s" stroke-width="1.4" stroke-dasharray="4 4"/>'
          % (bez(x0, y0 + r, x1, y1 - 3), EDGE))
        ports.append((x1, y1 - 3))
    for p, c in edges:
        if not intra(p, c):
            continue
        x0, y0 = xy(p)
        x1, y1 = child_top(c)
        w('<path d="%s" stroke="%s" stroke-width="4"/>'
          % (bez(x0, y0 + r, x1, y1), color_of(p)))
    w('</g>')
    for x, y in ports:
        w('<circle cx="%.1f" cy="%.1f" r="3" fill="%s" stroke="%s" stroke-width="1.4"/>'
          % (x, y, BG, EDGE))

    # Subject nodes.
    for n in aig.nodes:
        x, y = xy(n)
        w('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#FFFFFF" '
          'stroke-width="2" filter="url(#lift)"/>' % (x, y, r, color_of(n)))
        w('<text x="%.1f" y="%.1f" font-family="%s" font-size="11.5" font-weight="600" '
          'text-anchor="middle" fill="#FFFFFF">%s</text>' % (x, y - 0.5, MONO, escape(n)))
        w('<text x="%.1f" y="%.1f" font-size="8.5" letter-spacing="0.3" '
          'text-anchor="middle" fill="#FFFFFF" fill-opacity="0.78">%s</text>'
          % (x, y + 11.5, node_type(aig, n)))

    # Primary-input leaves.
    for i, (_, _, name) in pos.items():
        if name is None:
            continue
        x, y = xy(i)
        pw = 2 * half_w(i)
        w('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="%d" fill="#FFFFFF" '
          'stroke="#C9CED6" stroke-width="1" filter="url(#lift)"/>'
          % (x - pw / 2, y - PI_H / 2, pw, PI_H, PI_H // 2))
        nw, _ = pi_parts(name, arrival[name])
        w('<text x="%.1f" y="%.1f" font-family="%s" font-size="11.5" '
          'fill="%s">%s</text>' % (x - pw / 2 + 10, y + 4, MONO, INK, escape(name)))
        w('<text x="%.1f" y="%.1f" font-family="%s" font-size="11.5" font-weight="600" '
          'fill="%s">%s</text>' % (x - pw / 2 + 10 + nw + 5, y + 4, MONO, INK_2,
                                   arr_text(arrival[name])))

    # Pattern badges: the cell name and the arrival time at its output, on the hull's
    # top, away from the incoming edge (the spec asks for the pattern name at its root).
    for n, (bx, by, bw) in badge.items():
        pn = pname_of_root[n]
        nw, _ = badge_parts(pn, arrival[n])
        bx, by = bx + tx, by + ty
        w('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" rx="%d" fill="%s" '
          'filter="url(#lift)"/>' % (bx, by, bw, BADGE_H, BADGE_H // 2, COLORS.get(pn, GREY)))
        w('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" font-weight="600" '
          'fill="#FFFFFF">%s</text>' % (bx + 10, by + 15, MONO, escape(pn)))
        w('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" font-weight="600" '
          'fill="#FFFFFF" fill-opacity="0.85">%s</text>' % (bx + 10 + nw + 7, by + 15, MONO,
                                            arr_text(arrival[n])))

    # Legend card.
    w('<rect x="%d" y="%d" width="%d" height="%d" rx="14" fill="#FFFFFF" stroke="%s" '
      'stroke-width="1" filter="url(#card)"/>' % (lx, ly, LW, LH, HAIR))
    cx, cy, right = lx + LP, ly + LP + 14, lx + LW - LP
    w('<text x="%d" y="%d" font-size="13.5" font-weight="600" fill="%s">Legend</text>'
      % (cx, cy, INK))

    def section(y, label):
        w('<text x="%d" y="%d" font-size="11" font-weight="500" fill="%s">%s</text>'
          % (cx, y, INK_3, label))

    cy += 30
    section(cy, "Library cells")
    w('<text x="%d" y="%d" font-size="11" text-anchor="end" fill="%s">area, delay</text>'
      % (right, cy, INK_3))
    for pn in used:
        cy += 24
        w('<rect x="%d" y="%d" width="12" height="12" rx="3" fill="%s"/>'
          % (cx, cy - 10, COLORS.get(pn, GREY)))
        w('<text x="%d" y="%d" font-family="%s" font-size="11.5" fill="%s">%s</text>'
          % (cx + 22, cy, MONO, INK, escape(pn)))
        w('<text x="%d" y="%d" font-family="%s" font-size="11" text-anchor="end" '
          'fill="%s">%d, %d</text>' % (right, cy, MONO, INK_2,
                                       masks[pn]["area"], masks[pn]["delay"]))

    cy += 22
    w('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (cx, cy - 6, right, cy - 6, HAIR))
    cy += 24
    section(cy, "Summary")
    for label, val in stats:
        cy += 24
        w('<text x="%d" y="%d" font-size="11.5" fill="%s">%s</text>' % (cx, cy, INK_2, label))
        w('<text x="%d" y="%d" font-family="%s" font-size="12" font-weight="600" '
          'text-anchor="end" fill="%s">%s</text>' % (right, cy, MONO, INK, escape(val)))

    if any(n not in cover_of for n in aig.nodes):
        w('<text x="%d" y="%d" font-size="12" fill="#B42318">Some nodes are not covered '
          'by any cell in the mapping (grey)</text>' % (PAD, H - 18))
    w('</svg>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: draw.py FILE (map|delay|MAPPING)")
    if sys.argv[2] in ("map", "area", "delay"):
        sys.stdout.write(draw(sys.argv[1], mode="delay" if sys.argv[2] == "delay" else "map"))
    else:
        sys.stdout.write(draw(sys.argv[1], sys.argv[2]))
