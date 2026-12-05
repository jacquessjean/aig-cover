// Builds slides.pptx (full deck, 20-30 slides) and presentation.pptx (10-minute talk).
const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");
const sharp = require("sharp");
const { applyTheme } = require("C:/Users/jacqu/.claude/skills/synced/f01207b0-46ed-4ca1-9455-35a8bca0622a_e2910d66-45e4-413b-96e3-3a4096953bf0/pptx/scripts/apply_theme.js");

const REPO = "D:/AUC/Fall '26/CSCE 3304 - Digital Design II/Projects/aig-covering";
const RES = REPO + "/experiments/results/";
const IMG = path.join(__dirname, "img") + "/";
const OUT = REPO + "/";

const THEME = {
  name: "Tree Covering",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "16202C", lt1: "FFFFFF", dk2: "1F3A4D", lt2: "F2F4F6",
    accent1: "00A37A", accent2: "F47230", accent3: "257DE0", accent4: "7B4FB0",
    accent5: "C08A1E", accent6: "5B6573", hlink: "257DE0", folHlink: "7B4FB0",
  },
};
const INK = "16202C", MUTED = "5B6573", PANEL = "F2F4F6", LINE = "D9DEE3";
const GREEN = "00A37A", ORANGE = "F47230", BLUE = "257DE0", PURPLE = "7B4FB0", DARK = "13202D";
const W = 13.333, H = 7.5, MX = 0.6;

const SIZES = {};
async function measure(files) {
  for (const f of files) {
    const m = await sharp(f).metadata();
    SIZES[f] = [m.width, m.height];
  }
}

function makeDeck() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.author = "Jacques Jean Elia";
  pres.title = "Tree-covering technology mapping";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: "FFFFFF" },
    objects: [
      { text: { text: "Tree-covering technology mapping  ·  CSCE 3304  ·  Jacques Jean Elia",
        options: { x: MX, y: H - 0.45, w: 8, h: 0.3, fontSize: 10, color: "8A939E", margin: 0 } } },
    ],
    slideNumber: { x: W - 1.1, y: H - 0.45, w: 0.5, h: 0.3, fontSize: 10, color: "8A939E", align: "right" },
  });
  pres.defineSlideMaster({ title: "DARK", background: { color: DARK } });
  return pres;
}

// ---------- helpers ----------
function tag(s, text, color, x = MX, y = 0.42) {
  const w = 0.16 + text.length * 0.085;
  s.addShape("roundRect", { x, y, w, h: 0.3, rectRadius: 0.15, fill: { color }, line: { color } });
  s.addText(text, { x, y, w, h: 0.3, fontSize: 10, bold: true, color: "FFFFFF", align: "center",
    valign: "middle", margin: 0, fontFace: "Consolas", isTextBox: true, charSpacing: 0.5 });
}
function content(pres, section, color, title, sub) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  tag(s, section, color);
  s.addText(title, { x: MX, y: 0.8, w: W - 2 * MX, h: 0.75, fontFace: "Cambria", fontSize: 30, bold: true,
    color: INK, margin: 0, valign: "top", isTextBox: true });
  if (sub) s.addText(sub, { x: MX, y: 1.5, w: W - 2 * MX, h: 0.4, fontSize: 16, color: MUTED, margin: 0,
    isTextBox: true, valign: "top" });
  return s;
}
function img(s, file, x, y, w, h, opts = {}) {
  const [iw, ih] = SIZES[file];
  const r = Math.min(w / iw, h / ih);
  const ww = iw * r, hh = ih * r;
  const ax = opts.align === "left" ? x : x + (w - ww) / 2;
  s.addImage({ path: file, x: ax, y: y + (opts.top ? 0 : (h - hh) / 2), w: ww, h: hh,
    altText: opts.alt || path.basename(file) });
}
function text(s, t, x, y, w, h, o = {}) {
  s.addText(t, Object.assign({ x, y, w, h, fontSize: 15, color: INK, margin: 0, valign: "top", isTextBox: true,
    paraSpaceAfter: 6 }, o));
}
function bullets(s, items, x, y, w, h, o = {}) {
  const runs = items.map((it, i) => {
    const arr = Array.isArray(it) ? it : [it];
    return arr.map((r, j) => {
      const isObj = typeof r === "object";
      const opt = Object.assign({}, isObj ? r.options : {});
      if (j === 0) opt.bullet = { indent: 16 };
      if (j === arr.length - 1 && i < items.length - 1) opt.breakLine = true;
      return { text: isObj ? r.text : r, options: opt };
    });
  }).flat();
  s.addText(runs, Object.assign({ x, y, w, h, fontSize: 15, color: INK, margin: 0, valign: "top",
    paraSpaceAfter: 8, isTextBox: true }, o));
}
const B = (t) => ({ text: t, options: { bold: true } });
function card(s, x, y, w, h, head, body, color, o = {}) {
  s.addShape("roundRect", { x, y, w, h, rectRadius: 0.08, fill: { color: o.fill || PANEL }, line: { color: o.fill || PANEL } });
  s.addShape("ellipse", { x: x + 0.25, y: y + 0.27, w: 0.16, h: 0.16, fill: { color }, line: { color } });
  text(s, head, x + 0.55, y + 0.18, w - 0.75, 0.4, { fontSize: 16, bold: true, color: INK });
  if (Array.isArray(body)) bullets(s, body, x + 0.3, y + 0.68, w - 0.55, h - 0.8, { fontSize: o.size || 14 });
  else text(s, body, x + 0.3, y + 0.68, w - 0.55, h - 0.8, { fontSize: o.size || 14, color: "2B3642" });
}
function stat(s, x, y, w, big, label, color) {
  text(s, big, x, y, w, 0.9, { fontFace: "Cambria", fontSize: 44, bold: true, color });
  text(s, label, x, y + 0.9, w, 0.7, { fontSize: 13, color: MUTED });
}
function caption(s, t, x, y, w) {
  text(s, t, x, y, w, 0.35, { fontSize: 11, color: MUTED, italic: true });
}
function table(s, rows, x, y, w, colW, o = {}) {
  const data = rows.map((r, i) => r.map((c) => ({
    text: String(c), options: {
      bold: i === 0, color: i === 0 ? "FFFFFF" : INK, fill: { color: i === 0 ? (o.head || DARK) : (i % 2 ? "FFFFFF" : PANEL) },
      fontSize: o.size || 13, valign: "middle", margin: [3, 6, 3, 6],
    },
  })));
  s.addTable(data, { x, y, w, colW, border: { type: "solid", pt: 0.5, color: LINE }, rowH: o.rowH || 0.34 });
}
function dark(pres, kicker, title, sub, color = GREEN) {
  const s = pres.addSlide({ masterName: "DARK" });
  tag(s, kicker, color, MX, 2.35);
  text(s, title, MX, 2.85, W - 2 * MX, 1.6, { fontFace: "Cambria", fontSize: 40, bold: true, color: "FFFFFF" });
  if (sub) text(s, sub, MX, 4.45, W - 3, 1.2, { fontSize: 18, color: "B9C3CE" });
  return s;
}

// ---------- shared slides ----------
function titleSlide(pres, kind) {
  const s = pres.addSlide({ masterName: "DARK" });
  tag(s, "CSCE 3304 · PROJECT OPTION 5", GREEN, MX, 1.6);
  text(s, "Tree-covering technology mapping", MX, 2.1, 11, 1.0, { fontFace: "Cambria", fontSize: 44, bold: true, color: "FFFFFF" });
  text(s, "Mapping an AND-inverter tree onto nine standard cells, for minimum area or minimum delay, "
    + "and how the result compares with greedy, one-value DP, slack DP and ABC",
    MX, 3.15, 9.6, 1.0, { fontSize: 18, color: "B9C3CE" });
  text(s, "Jacques Jean Elia", MX, 5.3, 6, 0.4, { fontSize: 18, bold: true, color: "FFFFFF" });
  text(s, `Digital Design II · Fall 2026 · ${kind}`, MX, 5.75, 8, 0.4, { fontSize: 14, color: "B9C3CE" });
  // small tree motif on the right
  const nodes = [[11.2, 1.2, GREEN], [10.5, 2.3, ORANGE], [11.9, 2.3, GREEN], [10.1, 3.4, BLUE], [10.9, 3.4, ORANGE], [12.3, 3.4, PURPLE]];
  const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5]];
  for (const [a, b] of edges) {
    const x1 = nodes[a][0] + 0.2, y1 = nodes[a][1] + 0.4, x2 = nodes[b][0] + 0.2, y2 = nodes[b][1];
    s.addShape("line", { x: Math.min(x1, x2), y: y1, w: Math.abs(x2 - x1), h: y2 - y1, line: { color: "3A4B5C", width: 2 }, flipH: x2 < x1 });
  }
  for (const [x, y, c] of nodes) s.addShape("ellipse", { x, y, w: 0.4, h: 0.4, fill: { color: c }, line: { color: DARK, width: 2 } });
  return s;
}

function problemSlide(pres) {
  const s = content(pres, "THE PROBLEM", BLUE, "Turn a tree of ANDs and inverters into real cells",
    "Technology mapping: the step that turns technology-independent logic into a netlist of library gates");
  card(s, MX, 2.15, 3.85, 2.55, "Input", ["A subject tree: AND2 and INV nodes, one root", "Primary inputs, some with arrival times (.arrival c 4)"], BLUE);
  card(s, MX + 4.1, 2.15, 3.85, 2.55, "Output", ["A cover: every node inside exactly one cell", "AREA, or DELAY then AREA, and one line per cell"], GREEN);
  card(s, MX + 8.2, 2.15, 3.85, 2.55, "Rules", ["Area mode: minimum total area", "Timing mode: minimum root arrival, then minimum area", "Ties: smallest signature"], ORANGE);
  text(s, [B("Why it matters. "), { text: "Every synthesis flow ends here: the same logic can cost 40% more silicon, or be one gate slower, depending only on which cells cover it. Exact on trees (Keutzer 1987), NP-hard on general DAGs, so real tools split DAGs into trees or use heuristics." }],
    MX, 5.0, W - 2 * MX, 1.2, { fontSize: 15, color: "2B3642" });
  return s;
}

function librarySlide(pres) {
  const s = content(pres, "THE PROBLEM", BLUE, "Nine cells, each a small pattern of AND2 and INV");
  table(s, [
    ["Cell", "Pattern (as AIG)", "Area", "Delay"],
    ["INV", "INV(a)", 2, 1], ["NAND2", "INV(AND(a,b))", 3, 1], ["AND2", "AND(a,b)", 4, 2],
    ["NOR2", "AND(INV a, INV b)", 3, 2], ["NAND3", "INV(AND(AND(a,b),c))", 4, 2],
    ["AOI21", "AND(INV a, INV(AND(b,c)))", 4, 2], ["OAI21", "INV(AND(INV(AND(INV a, INV b)), c))", 4, 2],
    ["XNOR2", "two-level XOR shape, inputs used twice", 8, 3], ["XOR2", "INV of the XNOR2 shape", 8, 3],
  ], MX, 1.75, 7.6, [1.2, 4.6, 0.9, 0.9], { size: 13, rowH: 0.42 });
  card(s, 8.75, 1.75, 3.98, 2.0, "Bigger is cheaper", "NAND2 costs 3 but replaces INV+AND2 (6). The best cover uses the largest patterns that fit.", GREEN);
  card(s, 8.75, 3.95, 3.98, 2.0, "But not always faster", "INV over NOR2: area 5, delay 3. NAND2 over two INVs: area 7, delay 2. Area and delay pull apart.", ORANGE);
  return s;
}

function pipelineSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "From text file to cover in five passes",
    "src/cover.py · standard library only · every pass is linear in the tree size");
  const steps = [
    ["Parse", ".inputs, .arrival, .node, .root into a child map", BLUE],
    ["Order", "post-order DFS: children before parents", BLUE],
    ["Match", "every pattern variant at every node → (cell, inputs)", PURPLE],
    ["Cover", "area: DP, one best per node\ntiming: Pareto front per node", GREEN],
    ["Backtrack", "from the root, follow the stored choice down to the inputs", ORANGE],
  ];
  const bw = 2.2, gap = 0.27, y = 2.4;
  steps.forEach(([h, b, c], i) => {
    const x = MX + i * (bw + gap);
    s.addShape("roundRect", { x, y, w: bw, h: 2.5, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
    s.addShape("ellipse", { x: x + 0.2, y: y + 0.22, w: 0.5, h: 0.5, fill: { color: c }, line: { color: c } });
    text(s, String(i + 1), x + 0.2, y + 0.22, 0.5, 0.5, { fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    text(s, h, x + 0.2, y + 0.9, bw - 0.35, 0.4, { fontSize: 18, bold: true, fontFace: "Cambria" });
    text(s, b, x + 0.2, y + 1.35, bw - 0.35, 1.1, { fontSize: 13, color: "2B3642" });
    if (i < steps.length - 1) s.addShape("rightArrow", { x: x + bw + 0.03, y: y + 1.1, w: 0.21, h: 0.3, fill: { color: "AEB6BF" }, line: { color: "AEB6BF" } });
  });
  text(s, [B("Data structures. "), { text: "graph: dict node → children · matches: dict node → [(cell, inputs)] · area: one [cell, inputs, cost, signature] per node · timing: a list of non-dominated [cell, inputs, area, arrival, signature] per node." }],
    MX, 5.25, W - 2 * MX, 1.0, { fontSize: 14, color: "2B3642" });
  return s;
}

function encodingSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "A pattern is a pre-order list of child counts",
    "2 = AND2 node, 1 = INV node, 0 = a cell input pin. Matching walks the pattern and the tree together.");
  table(s, [
    ["Cell", "Encoding", "Reads as"],
    ["INV", "[1, 0]", "INV(pin)"],
    ["NAND2", "[1, 2, 0, 0]", "INV(AND(pin, pin))"],
    ["NOR2", "[2, 1, 0, 1, 0]", "AND(INV pin, INV pin)"],
    ["AOI21 (a)", "[2, 1, 0, 1, 2, 0, 0]", "AND(INV pin, INV(AND(pin, pin)))"],
    ["AOI21 (b)", "[2, 1, 2, 0, 0, 1, 0]", "AND(INV(AND(pin, pin)), INV pin)"],
    ["XOR2", "[1, 2, 1, 2, 3, 1, 4, …]", "3 and 4: pins that must be the same signal"],
  ], MX, 2.15, 7.9, [1.5, 2.8, 3.6], { size: 13, rowH: 0.42 });
  card(s, 8.85, 2.15, 3.88, 1.85, "Two variants per shape", "AIG children are ordered. A cell whose sub-pattern can sit on either side gets both shapes: NAND3, AOI21, OAI21 (2 each), XOR2/XNOR2 (4 each).", PURPLE, { size: 13 });
  card(s, 8.85, 4.2, 3.88, 1.85, "A real XOR", "Pins 3 and 4 each appear twice. The match is kept only if both copies are the same node, leaving exactly 2 distinct inputs. A look-alike with four inputs is rejected.", ORANGE, { size: 13 });
  return s;
}

function orderSlide(pres) {
  const s = content(pres, "REPORT ITEM 3", ORANGE, "Matching one input order only misses the AOI21",
    "dp_area unchanged, run with each cell cut to its first pattern variant");
  img(s, IMG + "aoi21_area.png", MX, 2.05, 5.6, 4.2, { alt: "draw picture of aoi21.txt covered by one AOI21" });
  caption(s, "aoi21.txt, area mode: one AOI21, area 4", MX, 6.3, 5.6);
  stat(s, 6.6, 2.05, 2.6, "4", "both orders: one AOI21", GREEN);
  stat(s, 9.2, 2.05, 3.3, "7", "one order: NOR2 + AND2 (the AND(INV(AND)) branch is on the other side)", ORANGE);
  table(s, [
    ["Tree", "Both orders", "One order"],
    ["aoi21", 4, 7], ["test_area_1", 32, 42], ["test_area_2", 50, 66], ["test_match_2", 40, 50], ["test_500_nodes", 972, 1017],
  ], 6.6, 3.85, 6.13, [2.9, 1.6, 1.63], { size: 13, rowH: 0.36 });
  text(s, "9 of 19 fixed trees get worse with one order: from +4.6% to +100%.", 6.6, 6.1, 6.1, 0.4, { fontSize: 13, color: MUTED });
  return s;
}

function areaDpSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "Area mode: dynamic programming, one best per node");
  s.addShape("roundRect", { x: MX, y: 1.75, w: 7.2, h: 1.25, rectRadius: 0.08, fill: { color: DARK }, line: { color: DARK } });
  text(s, "cost(v) = min_m [ area(m) + Σ cost(inputs of m) ]",
    MX + 0.35, 1.95, 6.6, 0.9, { fontFace: "Consolas", fontSize: 15, color: "FFFFFF", valign: "middle" });
  bullets(s, [
    [B("Post-order: "), "every input's cost is final before its parent is visited."],
    [B("Primary inputs cost 0."), " A match's inputs are where the next cells start."],
    [B("Ties: "), "keep the smaller signature, cell(sorted input signatures), as the handout asks."],
    [B("Backtrack: "), "a stack from the root. Pop a node, record its cell, push the stored match's non-input pins."],
    [B("Exact on a tree: "), "subtrees under different pins never share nodes, so their best covers can be chosen independently."],
  ], MX, 3.3, 7.2, 3.2, { fontSize: 15 });
  card(s, 8.3, 1.75, 4.43, 2.15, "Complexity", "O(n · m · p): n nodes, m = 18 pattern variants, p ≤ 12 pattern length. Linear in n: 3.8 ms for 2000 nodes.", BLUE, { size: 14 });
  card(s, 8.3, 4.1, 4.43, 2.2, "Exact and checked", "Same area as an independent Pareto mapper on all 93 area-mode trees of experiment 1. Grader 50/50; 33/33 unit tests.", GREEN, { size: 14 });
  return s;
}

function whyParetoSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "Timing mode: one value per node is not enough",
    "The fastest cover of a subtree is not always worth paying for: its parent may wait for a later input anyway");
  img(s, RES + "late_curve.png", MX, 2.1, 6.4, 4.3, { alt: "late.txt area against root arrival" });
  card(s, 7.35, 2.1, 5.38, 1.95, "Keep a Pareto front", "Each node keeps every (area, arrival) pair that no other cover beats on both. late.txt's root: {(14, 8), (11, 9)}.", GREEN, { size: 14 });
  card(s, 7.35, 4.25, 5.38, 2.15, "First version → rewrite", "My first timing mode mixed a one-value DP with front entries. I rewrote it as a full Pareto DP and moved the one-value DP into experiments/ as an alternative.", ORANGE, { size: 14 });
  return s;
}

function combineSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "Combining input fronts without trying every combination");
  const steps = [
    ["1", "Budgets", "Collect every arrival T that appears in the inputs' fronts."],
    ["2", "Cheapest by T", "For each T, every input takes its smallest-area point that arrives by T. If one has none, skip T."],
    ["3", "Candidate", "area = cell + Σ chosen areas; arrival = cell delay + T."],
    ["4", "Prune", "Drop points that are larger and not faster, and exact duplicates (smaller signature kept)."],
  ];
  steps.forEach(([n, h, b], i) => {
    const y = 1.8 + i * 1.12;
    s.addShape("ellipse", { x: MX, y, w: 0.55, h: 0.55, fill: { color: GREEN }, line: { color: GREEN } });
    text(s, n, MX, y, 0.55, 0.55, { fontSize: 18, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    text(s, h, MX + 0.8, y - 0.02, 6.6, 0.35, { fontSize: 17, bold: true });
    text(s, b, MX + 0.8, y + 0.36, 6.6, 0.7, { fontSize: 14, color: "2B3642" });
  });
  card(s, 8.1, 1.8, 4.63, 2.1, "Why that is enough", "Any combination has some latest input, at time T. Swapping every other input for its cheapest point by T keeps the arrival and never adds area, so the full product of fronts is never needed.", BLUE, { size: 13 });
  card(s, 8.1, 4.1, 4.63, 2.25, "Backtracking with a budget", "Root: minimum arrival, then minimum area. Going down, each node gets budget − cell delay and takes its smallest point that meets it.", ORANGE, { size: 13 });
  return s;
}

function lateCoversSlide(pres) {
  const s = content(pres, "REPORT ITEM 1", ORANGE, "late.txt: the fastest cover is not the smallest");
  img(s, IMG + "late_area.png", MX, 1.6, 4.4, 4.0, { alt: "late.txt area-mode cover: NOR2 over XNOR2" });
  img(s, IMG + "late_delay.png", MX + 4.5, 1.6, 4.4, 4.0, { alt: "late.txt timing-mode cover: AOI21 over two NAND2 and two INV" });
  caption(s, "Area mode: XNOR2 + NOR2 → area 11, arrival 9", MX, 5.65, 4.4);
  caption(s, "Timing mode: AOI21, 2×NAND2, 2×INV → area 14, arrival 8", MX + 4.5, 5.65, 4.4);
  card(s, 9.75, 1.6, 2.98, 4.4, "Which inputs", [
    "c arrives at 4, e at 4, f at 2.",
    "XNOR2 has delay 3 and takes c: 4 + 3 + 2 (NOR2) = 9.",
    "Splitting the XOR into NAND2s puts only one fast cell after c: 4+1 → 5, 6, then AOI21 → 8.",
    "One time unit costs 3 area.",
  ], BLUE, { size: 13 });
  return s;
}

function curveSlide(pres) {
  const s = content(pres, "REPORT ITEM 2", ORANGE, "late.txt: the minimum area for every reachable arrival",
    "All 25 legal covers enumerated by brute force (experiments/report_items.py)");
  img(s, RES + "late_curve.png", MX, 2.1, 7.4, 4.5, { alt: "area-delay curve with both covers marked" });
  table(s, [["Root arrival", "Minimum area", "Cover"], [8, 14, "timing mode"], [9, 11, "area mode"], [10, 15, ""], [11, 15, ""], [12, 20, ""], [13, 25, ""]],
    8.35, 2.1, 4.38, [1.5, 1.5, 1.38], { size: 13, rowH: 0.38 });
  text(s, "Only 8 and 9 are on the Pareto front: a cover that is slower than 9 is also larger, so no one would pick it. The front is exactly what run.py delay keeps at the root.",
    8.35, 4.95, 4.38, 1.5, { fontSize: 13, color: "2B3642" });
  return s;
}

function runtimeSlide(pres) {
  const s = content(pres, "REPORT ITEM 4", ORANGE, "Both modes are linear; timing mode costs about 2×");
  img(s, RES + "runtime_report.png", MX, 1.6, W - 2 * MX, 3.6, { alt: "run time plots" });
  bullets(s, [
    [B("Per match, "), "timing mode tries at most Σk budgets (k = points kept per input) and scans each input front for each: O((Σk)²). Per node it is O(m · k²)."],
    [B("In practice k stays tiny: "), "1.10 points per node on average, at most 4–7, even when input arrivals spread over [0, 200]. So the time per node stays flat at about 4 µs."],
    [B("Fronts are bounded "), "by the number of distinct arrival times below a node. A deep tree with many real area/delay trade-offs would grow them, and the time with them."],
  ], MX, 5.3, W - 2 * MX, 1.7, { fontSize: 13.5, paraSpaceAfter: 4 });
  return s;
}

function testingSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "How I know it is right");
  stat(s, MX, 1.8, 2.8, "50/50", "grade.py cover: core, full and draw", GREEN);
  stat(s, MX + 3.1, 1.8, 2.8, "33/33", "unit and regression tests (tests/run_all.py)", BLUE);
  stat(s, MX + 6.2, 1.8, 2.8, "221", "covers cross-checked against an independent Pareto mapper (93 area, 128 timing)", PURPLE);
  stat(s, MX + 9.3, 1.8, 2.8, "100%", "covers legal: each node covered once, by a real match", ORANGE);
  bullets(s, [
    [B("Hand-made cases "), "in tests/my_tests: XOR look-alikes, ties settled by the signature, both AND2 orders, late inputs."],
    [B("Every experiment cover is validated "), "(common.check_cover), and run.py's printed AREA/DELAY must equal the score of the cover it prints."],
    [B("Tricky parts: "), "storing several options per node in timing mode without duplicates, and accepting an XOR only when it is a real XOR."],
  ], MX, 3.85, W - 2 * MX, 2.5, { fontSize: 15 });
  return s;
}

function readingSlides(pres) {
  const s1 = content(pres, "RESEARCH", PURPLE, "What I read: tree covering");
  card(s1, MX, 1.7, 3.95, 2.75, "DAGON (Keutzer)", "Split the subject DAG into trees at fanout points, then cover each tree by DP over pattern matches. Optimal per tree. My area mode is this method.", PURPLE, { size: 14 });
  card(s1, MX + 4.12, 1.7, 3.95, 2.75, "Rudell's thesis", "Tree covering for area and for delay. Adds inverter pairs on every edge so a pattern can choose either polarity, and load-dependent delay.", PURPLE, { size: 14 });
  card(s1, MX + 8.24, 1.7, 3.89, 2.75, "NOA (Chaudhary & Pedram)", "Keep an area/delay trade-off curve at every node and choose the minimum area that meets the delay constraint. My timing mode is this idea, with exact fronts.", PURPLE, { size: 13 });
  text(s1, [
    { text: "K. Keutzer, “DAGON: Technology binding and local optimization by DAG matching,” Proc. 24th DAC, 1987, pp. 341–347.", options: { breakLine: true } },
    { text: "R. Rudell, “Logic Synthesis for VLSI Design,” Ph.D. thesis, UC Berkeley, Memo UCB/ERL M89/49, 1989.", options: { breakLine: true } },
    { text: "K. Chaudhary and M. Pedram, “A near optimal algorithm for technology mapping minimizing area under delay constraints,” Proc. 29th DAC, 1992, pp. 492–498.", options: { breakLine: true } },
    { text: "E. Kounalakis, “Performing technology mapping and optimization by DAG covering: a review of traditional approaches” (survey of DAGON, NOA and DOT)." },
  ], MX, 4.75, W - 2 * MX, 1.6, { fontSize: 12, color: MUTED, paraSpaceAfter: 2 });

  const s2 = content(pres, "RESEARCH", PURPLE, "What I read: ABC and cut-based mapping");
  card(s2, MX, 1.7, 3.95, 2.75, "DAG-aware AIG rewriting", "Replace small AIG pieces with smaller equivalents while counting shared nodes, alternating with balancing. Cuts area before mapping without slowing the circuit.", PURPLE, { size: 14 });
  card(s2, MX + 4.12, 1.7, 3.95, 2.75, "Priority cuts", "Map on cuts (sets of inputs that separate a node) instead of fixed tree shapes. Keep only the few best cuts per node, so time and memory stay linear.", PURPLE, { size: 14 });
  card(s2, MX + 8.24, 1.7, 3.89, 2.75, "ABC", "The open-source system that implements these: strash, rewriting, dch choices, the map and amap standard-cell mappers, and cec equivalence checking.", PURPLE, { size: 13 });
  text(s2, [
    { text: "A. Mishchenko, S. Chatterjee, R. Brayton, “DAG-aware AIG rewriting: a fresh look at combinational logic synthesis,” Proc. 43rd DAC, 2006, pp. 532–535.", options: { breakLine: true } },
    { text: "A. Mishchenko, S. Cho, S. Chatterjee, R. Brayton, “Combinational and sequential mapping with priority cuts,” Proc. ICCAD, 2007, pp. 354–361.", options: { breakLine: true } },
    { text: "R. Brayton and A. Mishchenko, “ABC: An academic industrial-strength verification tool,” Proc. CAV 2010, LNCS 6174, pp. 24–40." },
  ], MX, 4.75, W - 2 * MX, 1.4, { fontSize: 12, color: MUTED, paraSpaceAfter: 2 });
}

function exp1Setup(pres) {
  const s = content(pres, "ALTERNATIVE 1", BLUE, "Greedy vs. one-value DP vs. Pareto, in both modes",
    "Same parser and matcher for all; only the covering step changes (experiments/experiment1.py)");
  table(s, [
    ["Mode", "Greedy", "DP (one value per node)", "Pareto (front per node)"],
    ["Area", "largest pattern first, top-down", "run.py map", "min area, then min arrival"],
    ["Delay", "fastest cover at every node, no recovery", "min arrival + top-down area recovery", "run.py delay"],
  ], MX, 2.2, W - 2 * MX, [1.2, 3.6, 3.65, 3.68], { size: 14, rowH: 0.55 });
  card(s, MX, 4.2, 3.9, 2.1, "Random trees", "10 to 2000 nodes, 5 seeds per size, 8 shared inputs; delay mode adds input arrivals in [0, 6].", BLUE, { size: 13 });
  card(s, MX + 4.12, 4.2, 3.9, 2.1, "Trap trees", "Copies of an 18-node motif that fools the one-value DP, joined so every copy is critical.", ORANGE, { size: 13 });
  card(s, MX + 8.24, 4.2, 3.89, 2.1, "Fixed trees", "The 6 public trees and my 12 hand-made trees. Every cover is checked for legality.", GREEN, { size: 13 });
  return s;
}

function exp1Area(pres) {
  const s = content(pres, "ALTERNATIVE 1 · RESULTS", BLUE, "Area: DP and Pareto are exact, greedy is not");
  img(s, RES + "exp1_random_area.png", MX, 1.6, W - 2 * MX, 4.3, { alt: "experiment 1 area gaps on random trees" });
  bullets(s, [
    [B("Area mode: "), "greedy +2.8% on random trees (worst +24%), +42% on trap trees. Largest-first grabs a big pattern that forces expensive cells below it."],
    [B("Delay mode: "), "all reach the same minimum delay; the area differences are small on random trees, but see the trap trees."],
  ], MX, 6.0, W - 2 * MX, 1.0, { fontSize: 13.5, paraSpaceAfter: 3 });
  return s;
}

function exp1Delay(pres) {
  const s = content(pres, "ALTERNATIVE 1 · RESULTS", BLUE, "Among equal-area covers, only Pareto picks the fastest");
  img(s, RES + "exp1_random_delay.png", MX, 1.6, W - 2 * MX, 4.3, { alt: "experiment 1 delay gaps on random trees" });
  bullets(s, [
    [B("Area mode: "), "DP breaks area ties by signature, which knows nothing about time: +3.1% later on average (worst +13%). Pareto knows each cover's arrival and takes the fastest minimum-area one."],
    [B("Delay mode: "), "every method except largest-first reaches the minimum delay, which is exact for one value per node on a tree."],
  ], MX, 6.0, W - 2 * MX, 1.0, { fontSize: 13.5, paraSpaceAfter: 3 });
  return s;
}

function trapSlide(pres) {
  const s = content(pres, "ALTERNATIVE 1 · RESULTS", BLUE, "Trap trees: DP's area recovery does worse than none");
  img(s, RES + "exp1_trap_area.png", 5.0, 1.6, 7.73, 3.3, { alt: "trap tree area gaps" });
  s.addShape("roundRect", { x: MX, y: 1.6, w: 4.15, h: 1.05, rectRadius: 0.08, fill: { color: DARK }, line: { color: DARK } });
  text(s, "AND2( XOR2(a,b), INV(AND2( INV(AND2(INV c, INV d)), INV(AND2(AND2(f,g),h)) )) )",
    MX + 0.2, 1.7, 3.8, 0.85, { fontFace: "Consolas", fontSize: 11, color: "FFFFFF", valign: "middle" });
  stat(s, MX, 2.85, 1.9, "26", "DP, one copy", ORANGE);
  stat(s, MX + 2.1, 2.85, 1.9, "21", "Pareto, same delay 5", GREEN);
  bullets(s, [
    [B("The mistake: "), "DP estimates each input at its unconstrained minimum area. Under AND2 the c/d branch must be one level faster, so its cheapest cover (INV over NOR2: 5, delay 3) is too slow and it pays for NAND2 over two INVs (7, delay 2)."],
    [B("Pareto knows "), "the minimum area at every arrival, so it never promises an area it cannot deliver in time."],
    [B("Delay mode: "), "DP +20.2% area, greedy with no recovery +9.4%, Pareto 0. With random arrivals DP falls to +3.8%: the mistake needs tight timing."],
  ], MX, 4.95, W - 2 * MX, 2.0, { fontSize: 13, paraSpaceAfter: 3 });
  return s;
}

function exp1Runtime(pres) {
  const s = content(pres, "ALTERNATIVE 1 · RESULTS", BLUE, "Run time: all linear, ordered greedy < DP < Pareto");
  img(s, RES + "exp1_random_runtime.png", MX, 1.6, W - 2 * MX, 4.3, { alt: "experiment 1 run time" });
  text(s, "Greedy makes one pass and keeps no tables. DP keeps one value per node. Pareto keeps a front and merges input fronts at every match: about 2× DP, yet still a few milliseconds for 2000 nodes. Exactness costs a constant factor, not a worse growth rate.",
    MX, 6.0, W - 2 * MX, 0.9, { fontSize: 14, color: "2B3642" });
  return s;
}

function slackSlide(pres) {
  const s = content(pres, "ALTERNATIVE 2", ORANGE, "Slack-budgeted DP: same cover as DP on every tree",
    "Forward min-delay pass → backward required times → top-down cheapest match that meets its required time");
  img(s, RES + "slack_vs_dp.png", MX, 2.05, 7.6, 3.9, { alt: "slack DP vs DP" });
  stat(s, 8.6, 2.05, 4.0, "128 / 128", "trees with the identical cover", ORANGE);
  stat(s, 8.6, 3.75, 4.0, "1.8×", "DP's run time: it visits every node, not only the cover's", MUTED);
  text(s, [B("Why no gain: "), { text: "its extra machinery takes the minimum required time over a node's fanouts. In a tree every node has one parent, so it reduces to DP's top-down walk. It would matter on a DAG." }],
    8.6, 5.3, 4.13, 1.6, { fontSize: 13, color: "2B3642" });
  return s;
}

function abcSetup(pres) {
  const s = content(pres, "ALTERNATIVE 3 · ABC", PURPLE, "ABC on the same trees with the same nine cells",
    "experiments/abc_compare.py · yosys-abc in WSL · cells in genlib (abc/lib9.genlib)");
  const rows = [
    ["strash; map -a", "Cut-based Boolean matching with supergates, area only", BLUE],
    ["strash; amap", "A separate area-oriented mapper with its own area recovery", GREEN],
    ["strash; map", "Minimum delay first, then area recovery that keeps the delay", ORANGE],
    ["strash; dch; map", "Rewrite several ways, prove equal nodes with SAT, keep them as choices", PURPLE],
  ];
  rows.forEach(([c, d, col], i) => {
    const y = 2.2 + i * 0.85;
    s.addShape("roundRect", { x: MX, y, w: 2.8, h: 0.6, rectRadius: 0.3, fill: { color: col }, line: { color: col } });
    text(s, c, MX, y, 2.8, 0.6, { fontFace: "Consolas", fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    text(s, d, MX + 3.05, y + 0.1, 5.0, 0.6, { fontSize: 14, color: "2B3642" });
  });
  card(s, 8.6, 2.2, 4.13, 1.8, "Checked, not trusted", "Every ABC netlist passes cec against the input tree; area and delay are recomputed from its gates with our cell table.", GREEN, { size: 13 });
  card(s, 8.6, 4.2, 4.13, 1.6, "Limit", "This ABC build ignores .input_arrival, so trees with late inputs are compared on area only.", ORANGE, { size: 13 });
  text(s, "strash builds an AIG and merges identical AND nodes, so shared logic is paid for once. Our input is a tree; ABC may turn it into a DAG.",
    MX, 5.75, 7.9, 0.8, { fontSize: 13, color: MUTED });
  return s;
}

function abcResults(pres) {
  const s = content(pres, "ALTERNATIVE 3 · RESULTS", PURPLE, "ABC wins on area, and the reasons are not equal");
  img(s, RES + "abc_area.png", MX, 1.55, W - 2 * MX, 3.7, { alt: "ABC area against our DP" });
  card(s, MX, 5.3, 3.95, 1.65, "Random: unfair", "27 of 40 compute a constant; dch proves it (−100%). Repeated inputs let strash share subtrees.", MUTED, { size: 12 });
  card(s, MX + 4.12, 5.3, 3.95, 1.65, "Trap: we win small", "Up to 40 nodes map −a is +13–17% larger than our exact cover; map's delay equals ours on 35/35.", ORANGE, { size: 12 });
  card(s, MX + 8.24, 5.3, 3.89, 1.65, "Read-once: fair", "No sharing, no constants, still −17 to −19%: polarity. Boolean matching absorbs inverters we must pay for.", PURPLE, { size: 12 });
  return s;
}

function abcWhere(pres) {
  const s = content(pres, "ALTERNATIVE 3 · RESULTS", PURPLE, "Where exact tree covering still beats ABC");
  table(s, [
    ["Tree", "Our area (exact)", "map -a", "amap", "map", "dch; map"],
    ["late", 11, 14, 11, 14, 14], ["test_match_2", 40, 49, 41, 49, 49], ["test_delay_2", 10, 12, 10, 18, 18],
    ["test_delay_3", 23, 23, 25, 27, 27], ["test_area_1", 32, 37, 33, 37, 31],
  ], MX, 1.8, 7.6, [2.0, 1.6, 1.0, 1.0, 1.0, 1.0], { size: 14, rowH: 0.45 });
  card(s, 8.55, 1.8, 4.18, 2.3, "Why we win here", "On a tree with nothing to share, DP is provably minimum for its pattern set. ABC's area recovery is a heuristic: area flow is an estimate, and map optimizes delay first.", GREEN, { size: 13 });
  card(s, 8.55, 4.3, 4.18, 2.3, "Why ABC wins elsewhere", "Sharing (strash), constants (dch), and polarity: it can implement a node's complement for free. Our matcher is structural; Rudell's inverter pairs would close part of that gap.", PURPLE, { size: 13 });
  text(s, "Over 133 trees, amap is smaller on 109, equal on 10, larger on 14. map is never slower than run.py delay (126 trees with all arrivals 0).",
    MX, 4.75, 7.6, 1.0, { fontSize: 13, color: MUTED });
  return s;
}

function summarySlide(pres) {
  const s = content(pres, "CONCLUSION", GREEN, "What won, and why");
  const rows = [
    ["Area mode", "DP = Pareto (exact)", "Greedy loses up to 57%: one big pattern can force expensive cells below it.", GREEN],
    ["Timing mode", "Pareto", "One-value DP promises areas it cannot deliver on time: +20% on trap trees.", GREEN],
    ["Run time", "Greedy", "All linear. Pareto is about 2× DP because fronts stay at ~1.1 points.", BLUE],
    ["Slack DP", "Tie with DP", "Fanout-aware required times do nothing on a tree.", ORANGE],
    ["vs. ABC", "ABC, mostly", "Sharing, constants and polarity. Exact DP still wins on small trees.", PURPLE],
  ];
  rows.forEach(([a, w, why, c], i) => {
    const y = 1.75 + i * 0.95;
    s.addShape("roundRect", { x: MX, y, w: W - 2 * MX, h: 0.8, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
    s.addShape("ellipse", { x: MX + 0.25, y: y + 0.32, w: 0.16, h: 0.16, fill: { color: c }, line: { color: c } });
    text(s, a, MX + 0.6, y + 0.2, 2.2, 0.4, { fontSize: 16, bold: true });
    text(s, w, MX + 2.8, y + 0.2, 2.6, 0.4, { fontSize: 16, bold: true, color: c });
    text(s, why, MX + 5.4, y + 0.2, 6.6, 0.5, { fontSize: 14, color: "2B3642" });
  });
  return s;
}

function limitsSlide(pres) {
  const s = content(pres, "CONCLUSION", GREEN, "What does not work yet, and what is next");
  card(s, MX, 1.75, 5.95, 4.6, "Limits", [
    "Trees only: a DAG must be split at fanouts first, and shared logic is paid for twice.",
    "Structural matching: an inverter costs area even where a complemented cell would absorb it.",
    "Delay is a fixed number per cell: no load or fanout effect.",
    "The ABC comparison has no late inputs (this ABC build ignores .input_arrival).",
    "Code: the duplicate-match check in match_graph never fires (no duplicates seen); the DFS uses a list membership test (O(n²) in the worst case).",
  ], ORANGE, { size: 14 });
  card(s, MX + 6.18, 1.75, 5.95, 4.6, "Next", [
    "Inverter pairs (Rudell): INV-INV on internal edges plus a free WIRE pattern, to measure how much of ABC's read-once gap is polarity.",
    "DAG covering: split at fanouts vs. cover the DAG whole; slack DP should finally differ from DP there.",
    "Load-dependent delay, as in Rudell's timing chapter.",
  ], GREEN, { size: 14 });
  return s;
}

function aiSlide(pres) {
  const s = content(pres, "CONCLUSION", GREEN, "AI use and how to reproduce everything");
  card(s, MX, 1.75, 5.95, 4.5, "AI use (full log in AI_USE.md)", [
    "Core algorithm in src/cover.py: written by me; AI used to understand the handout, generate test cases and review.",
    "experiments/: greedy, one-value DP, slack DP, the Pareto reference, trap trees, plots and the report script written with Claude Code, reviewed and run by me.",
    "ABC comparison: written by me in WSL.",
    "This deck: drafted with Claude Code from my notes and results.",
  ], PURPLE, { size: 13 });
  card(s, MX + 6.18, 1.75, 5.95, 4.5, "Reproduce", [
    { text: "python run.py map|delay FILE", options: { fontFace: "Consolas" } },
    { text: "python run.py draw FILE map", options: { fontFace: "Consolas" } },
    { text: "python experiments/experiment1.py", options: { fontFace: "Consolas" } },
    { text: "python experiments/compare_slack_dp.py", options: { fontFace: "Consolas" } },
    { text: "python experiments/report_items.py", options: { fontFace: "Consolas" } },
    { text: "python experiments/abc_compare.py   (WSL)", options: { fontFace: "Consolas" } },
  ], BLUE, { size: 13 });
  return s;
}

// ---------- extra talk slides ----------
const NODE = 0.5;
function drawTree(s, spec, x, y, w, h) {
  // spec: { t: "AND"|"INV"|"PIN", label, color, kids: [] }
  let leaves = 0, depth = 0;
  const walk = (n, d) => { n.d = d; depth = Math.max(depth, d); if (!n.kids || !n.kids.length) { n.leaf = leaves++; } else n.kids.forEach((k) => walk(k, d + 1)); };
  walk(spec, 0);
  const dx = leaves > 1 ? (w - NODE) / (leaves - 1) : 0, dy = depth ? (h - NODE) / depth : 0;
  const place = (n) => { if (n.leaf !== undefined) n.x = x + n.leaf * dx; else { n.kids.forEach(place); n.x = n.kids.reduce((a, k) => a + k.x, 0) / n.kids.length; } n.y = y + n.d * dy; };
  place(spec);
  const lines = (n) => (n.kids || []).forEach((k) => {
    const x1 = n.x + NODE / 2, y1 = n.y + NODE / 2, x2 = k.x + NODE / 2, y2 = k.y + NODE / 2;
    s.addShape("line", { x: Math.min(x1, x2), y: y1, w: Math.max(Math.abs(x2 - x1), 0.001), h: y2 - y1, flipH: x2 < x1,
      line: { color: k.edge || "AEB6BF", width: k.edge ? 3 : 1.5, dashType: k.t === "PIN" ? "dash" : "solid" } });
    lines(k);
  });
  lines(spec);
  const nodes = (n) => {
    if (n.t === "PIN") {
      s.addShape("roundRect", { x: n.x - 0.05, y: n.y + 0.06, w: NODE + 0.1, h: 0.38, rectRadius: 0.19, fill: { color: n.color || "FFFFFF" }, line: { color: n.color ? n.color : "AEB6BF", width: 1.25 } });
      text(s, n.label, n.x - 0.05, n.y + 0.06, NODE + 0.1, 0.38, { fontSize: 12, bold: true, fontFace: "Consolas", align: "center", valign: "middle", color: n.color ? "FFFFFF" : INK });
    } else {
      const c = n.color || "8A939E";
      s.addShape("ellipse", { x: n.x, y: n.y, w: NODE, h: NODE, fill: { color: c }, line: { color: "FFFFFF", width: 1.5 } });
      text(s, n.t, n.x, n.y, NODE, NODE, { fontSize: 9, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
    }
    (n.kids || []).forEach(nodes);
  };
  nodes(spec);
}
const A = (kids, color, edge) => ({ t: "AND", kids, color, edge });
const I = (kid, color, edge) => ({ t: "INV", kids: [kid], color, edge });
const P = (label, color) => ({ t: "PIN", label, color });

function cellsTableSlide(pres) {
  const s = content(pres, "THE PROBLEM", BLUE, "The library: nine cells");
  table(s, [
    ["Cell", "Function", "Pattern in the AIG", "Area", "Delay"],
    ["INV", "¬a", "INV(a)", 2, 1],
    ["NAND2", "¬(ab)", "INV(AND(a, b))", 3, 1],
    ["AND2", "ab", "AND(a, b)", 4, 2],
    ["NOR2", "¬(a+b)", "AND(INV a, INV b)", 3, 2],
    ["NAND3", "¬(abc)", "INV(AND(AND(a, b), c))", 4, 2],
    ["AOI21", "¬(a+bc)", "AND(INV a, INV(AND(b, c)))", 4, 2],
    ["OAI21", "¬((a+b)c)", "INV(AND(INV(AND(INV a, INV b)), c))", 4, 2],
    ["XNOR2", "a ⊙ b", "AND(INV(AND(a, INV b)), INV(AND(INV a, b)))", 8, 3],
    ["XOR2", "a ⊕ b", "INV of the XNOR2 pattern", 8, 3],
  ], MX, 1.75, W - 2 * MX, [1.5, 1.7, 6.93, 1.0, 1.0], { size: 15, rowH: 0.47 });
  return s;
}

function variantsSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "One cell, several patterns: AOI21 = ¬(a + bc)",
    "AND2 children are ordered, so the same cell appears as a different tree depending on which side each part sits");
  const cardW = 5.75, y0 = 2.2;
  [[MX, "Variant 1", "[2, 1, 0, 1, 2, 0, 0]", A([I(A([P("b"), P("c")], PURPLE, PURPLE), PURPLE, PURPLE), I(P("a"), PURPLE, PURPLE)], PURPLE), "AND( INV(AND(b, c)), INV a )"],
   [MX + cardW + 0.38, "Variant 2", "[2, 1, 2, 0, 0, 1, 0]", A([I(P("a"), PURPLE, PURPLE), I(A([P("b"), P("c")], PURPLE, PURPLE), PURPLE, PURPLE)], PURPLE), "AND( INV a, INV(AND(b, c)) )  ← aoi21.txt"],
  ].forEach(([x, name, enc, tree, reads]) => {
    s.addShape("roundRect", { x, y: y0, w: cardW, h: 4.2, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
    text(s, name, x + 0.3, y0 + 0.2, 2.5, 0.4, { fontSize: 16, bold: true });
    text(s, enc, x + 2.4, y0 + 0.22, cardW - 2.7, 0.4, { fontSize: 14, fontFace: "Consolas", color: PURPLE, align: "right" });
    drawTree(s, tree, x + 1.5, y0 + 0.85, 2.7, 2.55);
    text(s, reads, x + 0.3, y0 + 3.6, cardW - 0.6, 0.4, { fontSize: 13, fontFace: "Consolas", color: "2B3642", align: "center" });
  });
  text(s, [B("Stored both ways: "), { text: "NAND3, AOI21 and OAI21 have 2 patterns each, XOR2 and XNOR2 4 each. The matcher walks a pattern with a stack, so it reads each AND's right child first. With only variant 1 stored, aoi21.txt costs 7 (NOR2 + AND2) instead of 4." }],
    MX, 6.5, W - 2 * MX, 0.6, { fontSize: 13, color: "2B3642" });
  return s;
}

function falseXorSlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "Same shape, not an XOR",
    "XOR2's pattern uses each input twice. It matches only if both copies are the same signal.");
  const cardW = 5.75, y0 = 2.1;
  const xs = [MX, MX + cardW + 0.38];
  const BLUEP = BLUE, ORP = ORANGE;
  // real XOR: xor2.txt
  s.addShape("roundRect", { x: xs[0], y: y0, w: cardW, h: 4.45, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
  text(s, "xor2.txt: inputs a, b", xs[0] + 0.3, y0 + 0.2, 4, 0.4, { fontSize: 16, bold: true });
  drawTree(s, I(A([I(A([P("a", BLUEP), I(P("b", ORP), PURPLE, PURPLE)], PURPLE, PURPLE), PURPLE, PURPLE), I(A([I(P("a", BLUEP), PURPLE, PURPLE), P("b", ORP)], PURPLE, PURPLE), PURPLE, PURPLE)], PURPLE, PURPLE), PURPLE),
    xs[0] + 0.55, y0 + 0.75, cardW - 1.1, 3.05);
  text(s, "a and a, b and b: one XOR2 · area 8", xs[0] + 0.3, y0 + 3.95, cardW - 0.6, 0.4, { fontSize: 14, bold: true, color: GREEN, align: "center" });
  // false XOR: notxor.txt
  const G = GREEN, O = ORANGE;
  s.addShape("roundRect", { x: xs[1], y: y0, w: cardW, h: 4.45, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
  text(s, "notxor.txt: inputs a, b, c, d", xs[1] + 0.3, y0 + 0.2, 4.5, 0.4, { fontSize: 16, bold: true });
  drawTree(s, I(A([I(A([P("a"), I(P("b"), O)], G, G), G), I(A([I(P("c"), O), P("d")], G, G), G)], BLUE, BLUE), BLUE),
    xs[1] + 0.55, y0 + 0.75, cardW - 1.1, 3.05);
  text(s, "a ≠ c, b ≠ d: XOR2 rejected · 3 NAND2 + 2 INV · area 13", xs[1] + 0.3, y0 + 3.95, cardW - 0.6, 0.4, { fontSize: 14, bold: true, color: ORANGE, align: "center" });
  text(s, "Colours on the right: blue NAND2 at the root, green NAND2s, orange INVs. If the check were missing, notxor.txt would print a single XOR2 of area 8: a wrong circuit.",
    MX, 6.65, W - 2 * MX, 0.5, { fontSize: 12.5, color: MUTED });
  return s;
}

function paretoWhySlide(pres) {
  const s = content(pres, "MY SOLUTION", GREEN, "Why timing mode keeps more than one option per node",
    "Subtree X = c OR d has two covers. Which one is right depends on the parent, which X cannot see yet.");
  // left: the subtree and its two covers
  s.addShape("roundRect", { x: MX, y: 2.1, w: 4.2, h: 4.75, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
  text(s, "Subtree X", MX + 0.3, 2.25, 3, 0.4, { fontSize: 16, bold: true });
  drawTree(s, I(A([I(P("c")), I(P("d"))])), MX + 1.0, 2.6, 2.2, 2.1);
  const opt = (y, color, name, cells, a, t) => {
    s.addShape("roundRect", { x: MX + 0.3, y, w: 3.6, h: 0.88, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color, width: 1.5 } });
    text(s, name, MX + 0.5, y + 0.1, 1.5, 0.35, { fontSize: 15, bold: true, color });
    text(s, cells, MX + 0.5, y + 0.5, 2.0, 0.35, { fontSize: 12.5, color: "2B3642" });
    text(s, `area ${a}\nready at ${t}`, MX + 2.55, y + 0.12, 1.25, 0.75, { fontSize: 13, bold: true, align: "right", color: INK });
  };
  opt(4.85, ORANGE, "Small", "INV over NOR2", 5, 3);
  opt(5.85, BLUE, "Fast", "NAND2 over 2 INVs", 7, 2);

  // right: two situations as timelines
  const X0 = 6.95, U = 0.7; // time 0 at X0, 0.7" per unit
  const scen = (y, title, yArr, rows, verdict, vcolor) => {
    s.addShape("roundRect", { x: 5.05, y, w: 7.68, h: 2.28, rectRadius: 0.08, fill: { color: PANEL }, line: { color: PANEL } });
    text(s, title, 5.3, y + 0.15, 7.2, 0.35, { fontSize: 15, bold: true });
    rows.forEach(([lab, color, ready, root, area, best], i) => {
      const ry = y + 0.65 + i * 0.5;
      text(s, lab, 5.3, ry, 1.5, 0.35, { fontSize: 13, bold: true, color, valign: "middle" });
      s.addShape("rect", { x: X0, y: ry + 0.05, w: ready * U, h: 0.25, fill: { color }, line: { color } });
      s.addShape("rect", { x: X0 + Math.max(ready, yArr) * U, y: ry + 0.05, w: 1 * U, h: 0.25, fill: { color: "8A939E" }, line: { color: "8A939E" } });
      text(s, `root ${root} · area ${area}${best ? "  ✓" : ""}`, X0 + (Math.max(ready, yArr) + 1) * U + 0.1, ry, 2.2, 0.35,
        { fontSize: 13, bold: best, color: best ? GREEN : MUTED, valign: "middle" });
    });
    // y arrival marker
    s.addShape("line", { x: X0 + yArr * U, y: y + 0.6, w: 0.001, h: 1.0, line: { color: INK, width: 1.5, dashType: "dash" } });
    text(s, `y arrives at ${yArr}`, X0 + yArr * U - 0.6, y + 1.62, 1.6, 0.3, { fontSize: 11, color: INK, align: "center" });
    text(s, verdict, 5.3, y + 1.9, 7.2, 0.35, { fontSize: 13, bold: true, color: vcolor });
  };
  text(s, "Parent: one cell with inputs X and y, delay 1 (grey). Bars show when X is ready.", 5.05, 2.1, 7.68, 0.3, { fontSize: 12, color: MUTED });
  scen(2.45, "Case 1: the other input y is early", 0,
    [["Small", ORANGE, 3, 4, 5, false], ["Fast", BLUE, 2, 3, 7, true]], "Needs the fast cover: root at 3, not 4", BLUE);
  scen(4.85, "Case 2: the other input y is late", 4,
    [["Small", ORANGE, 3, 5, 5, true], ["Fast", BLUE, 2, 5, 7, false]], "The parent waits for y anyway: the fast cover wastes 2 area", ORANGE);
  return s;
}

// ---------- decks ----------
async function buildFull() {
  const pres = makeDeck();
  titleSlide(pres, "Full deck");
  problemSlide(pres);
  librarySlide(pres);
  dark(pres, "PART 1", "My solution", "Parse, order, match, cover, backtrack. Exact in both modes.");
  pipelineSlide(pres);
  encodingSlide(pres);
  orderSlide(pres);
  areaDpSlide(pres);
  whyParetoSlide(pres);
  combineSlide(pres);
  lateCoversSlide(pres);
  curveSlide(pres);
  runtimeSlide(pres);
  testingSlide(pres);
  dark(pres, "PART 2", "Research and alternatives", "Five sources read, three alternatives built and measured.", PURPLE);
  readingSlides(pres);
  exp1Setup(pres);
  exp1Area(pres);
  exp1Delay(pres);
  trapSlide(pres);
  exp1Runtime(pres);
  slackSlide(pres);
  abcSetup(pres);
  abcResults(pres);
  abcWhere(pres);
  summarySlide(pres);
  limitsSlide(pres);
  aiSlide(pres);
  const f = OUT + "slides.pptx";
  await pres.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  console.log("wrote", f);
}

async function buildTalk() {
  const pres = makeDeck();
  let s = titleSlide(pres, "Presentation");
  s.addNotes("10 minutes, about 8 talking. Problem 1 min, approach 3, demo results 3, alternatives 1.");
  s = problemSlide(pres);
  s.addNotes("One minute. A subject tree of AND2 and INV nodes; nine cells; area mode minimises total area, timing mode minimises root arrival and then area. The same logic can cost very different area depending on the cells chosen.");
  s = cellsTableSlide(pres);
  s.addNotes("The nine cells: each is a small AND/INV pattern with an area and a delay.");
  s = pipelineSlide(pres);
  s.addNotes("Five passes. Post-order so children are always done first. Matching tries every pattern variant at every node; patterns are pre-order lists of child counts.");
  s = variantsSlide(pres);
  s.addNotes("AOI21 stored in both child orders; aoi21.txt needs variant 2, with one variant only it costs 7 instead of 4.");
  s = falseXorSlide(pres);
  s.addNotes("XOR2 uses each input twice; the match is kept only if both copies are the same signal. notxor.txt has four different inputs, so it is covered by NAND2s and INVs, area 13.");
  s = areaDpSlide(pres);
  s.addNotes("Area mode is classic tree DP: exact because subtrees never share nodes. Ties go to the smaller signature.");
  s = paretoWhySlide(pres);
  s.addNotes("X = c OR d: small cover (5, ready at 3) or fast (7, ready at 2). If y is early the parent needs the fast one; if y is late the fast one is wasted area. X cannot know, so it keeps both: its Pareto front.");
  s = combineSlide(pres);
  s.addNotes("Timing mode keeps a Pareto front per node. To combine fronts, for each budget T every input takes its cheapest point arriving by T. No full product needed.");
  s = content(pres, "DEMO RESULTS", ORANGE, "run.py on late.txt: both outputs match the expected files exactly");
  s.addShape("roundRect", { x: MX, y: 1.7, w: 3.0, h: 2.4, rectRadius: 0.08, fill: { color: DARK }, line: { color: DARK } });
  text(s, "$ run.py map late.txt\nAREA 11\nNOR2 n10\nXNOR2 n07", MX + 0.2, 1.85, 2.7, 2.1, { fontFace: "Consolas", fontSize: 13, color: "FFFFFF" });
  s.addShape("roundRect", { x: MX, y: 4.3, w: 3.0, h: 2.55, rectRadius: 0.08, fill: { color: DARK }, line: { color: DARK } });
  text(s, "$ run.py delay late.txt\nDELAY 8\nAREA 14\nAOI21 n10\nINV n01\nINV n04\nNAND2 n03\nNAND2 n06", MX + 0.2, 4.4, 2.7, 2.4, { fontFace: "Consolas", fontSize: 12, color: "FFFFFF" });
  img(s, IMG + "late_area.png", 3.85, 1.7, 4.3, 4.6, { alt: "late.txt area-mode cover" });
  img(s, IMG + "late_delay.png", 8.35, 1.7, 4.4, 4.6, { alt: "late.txt timing-mode cover" });
  caption(s, "Area: 11, arrival 9 · Timing: 14, arrival 8 · c arrives at 4 and XNOR2 has delay 3. grade.py: 50/50.", 3.85, 6.4, 8.9);
  s.addNotes("Reference bound: these are exact cases, the expected output must match line for line, and it does: grade.py gives 50/50. The XNOR2 takes the late input c and has delay 3, so the area cover reaches 9; splitting it into NAND2s reaches 8 for 3 more area.");
  s = curveSlide(pres);
  s.addNotes("All 25 covers of late.txt, enumerated. Only arrival 8 and 9 are worth having; the front at the root is exactly these two points.");
  s = trapSlide(pres);
  s.addNotes("Alternatives: greedy loses area badly in area mode. One-value DP gets the delay right but its area recovery trusts estimates it cannot meet: on trap trees it is 20% larger, worse than no recovery at all. Pareto is exact.");
  s = slackSlide(pres);
  s.addNotes("Slack-budgeted DP from the literature: forward min-delay pass, backward required times, then the cheapest match that meets each required time. On all 128 trees it picks exactly the same cover as the DP, at 1.8 times the run time. Its extra step takes the minimum required time over a node's fanouts; in a tree every node has one parent, so there is nothing to merge. It would matter on a DAG.");
  s = abcResults(pres);
  s.addNotes("ABC is smaller mostly because of sharing and constants, which a tree cover cannot see. On read-once trees the 17-19% gap is polarity. Exact DP still wins on small trees like late.txt: 11 vs 14.");
  s = summarySlide(pres);
  s.addNotes("Close: exact DP and Pareto are the right tools on trees; the next step is polarity (inverter pairs) and DAGs.");
  const f = OUT + "presentation.pptx";
  await pres.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  console.log("wrote", f);
}

(async () => {
  const files = [IMG + "late_area.png", IMG + "late_delay.png", IMG + "aoi21_area.png",
    ...fs.readdirSync(RES).filter((f) => f.endsWith(".png")).map((f) => RES + f)];
  await measure(files);
  await buildFull();
  await buildTalk();
})();
