"""Full check of the mapper: grader, expected answers, cover validity, input format,
draw, speed and the handout's program rules. Run everything with:

    python tests/run_all.py
"""
import ast
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import unittest

from harness import (GRADER_TIMEOUT, LIBRARY, REPO, CoverError, check_cover, fresh_repo,
                     parse_aig, run_cover, write_case)

GOLDEN = os.path.join(REPO, "tests", "golden", "cases.json")
FAST = bool(os.environ.get("COVER_TEST_FAST"))


def load_cases():
    with open(GOLDEN) as f:
        cases = json.load(f)["cases"]
    for c in cases:
        if "path" in c:
            with open(os.path.join(REPO, *c["path"].split("/"))) as f:
                c["text"] = f.read()
    return cases


CASES = load_cases()


def case_path(c):
    if "path" in c:
        return os.path.join(fresh_repo(), *c["path"].split("/"))
    return write_case(c["text"], c["name"])


class CoverTestCase(unittest.TestCase):
    maxDiff = None

    def run_ok(self, mode, *paths, **kw):
        r = run_cover(mode, *paths, **kw)
        if r.rc != 0:
            self.fail(f"run.py {mode} exited {r.rc}: {r.error_line()}")
        return r

    def check_against_golden(self, c, mode, lines):
        exp = c[mode]
        try:
            info = check_cover(c["text"], lines, mode)
        except CoverError as e:
            self.fail(f"illegal output: {e}\n{lines}")
        self.assertEqual(lines[:len(exp["header"])], exp["header"], "wrong AREA/DELAY")
        sigs = {s for s, a in info["readings"]
                if mode == "map" or a == info["delay"]}
        if mode == "delay":
            self.assertTrue(sigs, f"no reading of the cover reaches the root at DELAY {info['delay']}")
        self.assertIn(exp["signature"], sigs,
                      "cost is right but the tie-break picked a cover with a larger signature")
        if exp["lines"] is not None:
            self.assertEqual(lines[len(exp["header"]):], exp["lines"])
        return info


# ------------------------------------------------------------------ 1. the real grader

class T1OfficialGrader(unittest.TestCase):
    def test_grade_py_on_fresh_clone(self):
        sub = fresh_repo()
        p = subprocess.run([sys.executable, "grade.py", "cover", "--sub", sub], cwd=sub,
                           capture_output=True, text=True, timeout=1200)
        out = p.stdout
        rows = re.findall(r"^(PASS|FAIL|SKIP)\s+(\S+)(.*)$", out, re.M)
        fails = [f"{n}{d}" for s, n, d in rows if s == "FAIL"]
        self.assertFalse(fails, "grade.py reports FAIL:\n" + "\n".join(fails))
        passed = [n for s, n, _ in rows if s == "PASS"]
        self.assertGreaterEqual(len(passed), 7, f"expected 7 visible cases to pass:\n{out}")


# ------------------------------------------------------------------ 2. expected answers

class T2ExpectedAnswers(CoverTestCase):
    """Every case in tests/golden/cases.json, both modes: exact lines where the handout's
    tie rule decides the cover, otherwise AREA/DELAY, signature and legality."""

    def check_source(self, source):
        cases = [c for c in CASES if c["source"] == source
                 and not (FAST and c["nodes"] > 400)]
        self.assertTrue(cases)
        for c in cases:
            path = case_path(c)
            for mode in ("map", "delay"):
                with self.subTest(case=c["name"], mode=mode):
                    self.check_against_golden(c, mode, self.run_ok(mode, path).lines)

    def test_visible_cases(self):
        self.check_source("visible")

    def test_my_tests(self):
        self.check_source("my_tests")

    def test_edge_cases(self):
        self.check_source("edge")

    def test_generated_cases(self):
        self.check_source("generated")


# ------------------------------------------------------------------ 3. mode consistency

class T3ModeConsistency(CoverTestCase):
    """Area mode is the smallest cover, timing mode the fastest; neither can beat the other
    at its own objective."""

    def test_area_vs_timing(self):
        for c in CASES:
            if c["source"] == "generated" and c["nodes"] > 60:
                continue
            path = case_path(c)
            with self.subTest(case=c["name"]):
                m = self.run_ok("map", path).lines
                d = self.run_ok("delay", path).lines
                mi = check_cover(c["text"], m, "map")
                di = check_cover(c["text"], d, "delay")
                self.assertGreaterEqual(di["area"], mi["area"], "timing cover smaller than area cover")
                map_arrival = min(a for s, a in mi["readings"])
                self.assertLessEqual(di["delay"], map_arrival, "area cover faster than timing cover")


# ------------------------------------------------------------------ 4. input format

def variants(text):
    """The same tree written in other legal ways."""
    lines = text.replace("\r\n", "\n").split("\n")
    body = [l for l in lines if l.strip() and not l.strip().startswith("#")]
    nodes = [l for l in body if l.split()[0] == ".node"]
    rest = [l for l in body if l.split()[0] != ".node"]
    inputs = [l for l in rest if l.split()[0] == ".inputs"]
    arrivals = [l for l in rest if l.split()[0] == ".arrival"]
    root = [l for l in rest if l.split()[0] == ".root"]
    yield "CRLF line endings", "\r\n".join(lines)
    yield "tabs and extra spaces between tokens", "\n".join(re.sub(r" ", " \t  ", l) + " \t" for l in lines)
    # the format is whitespace-separated tokens, so a line may also start with whitespace
    yield "indented lines", "\n".join("  \t" + l for l in lines)
    yield "blank lines", "\n\n".join(lines) + "\n\n\n"
    yield "no final newline", "\n".join(body)
    yield "comments everywhere", "# header\n" + "\n".join(
        f"{l}  # comment {i} with .node fake AND2 x y" for i, l in enumerate(body)) + "\n# end\n"
    yield "comment glued to a token", "\n".join(l + "#x" for l in body) + "\n"
    yield "nodes listed root-first", "\n".join(inputs + arrivals + list(reversed(nodes)) + root) + "\n"
    yield "root before nodes", "\n".join(inputs + arrivals + root + nodes) + "\n"
    yield "arrivals after nodes", "\n".join(inputs + nodes + arrivals + root) + "\n"


class T4InputFormat(CoverTestCase):
    def test_format_variants(self):
        picks = [c for c in CASES if c["source"] in ("visible", "my_tests")] + \
                [c for c in CASES if c["name"].startswith("gen/medium")][:3]
        for c in picks:
            for label, text in variants(c["text"]):
                path = write_case(text, c["name"])
                for mode in ("map", "delay"):
                    with self.subTest(case=c["name"], variant=label, mode=mode):
                        self.check_against_golden(c, mode, self.run_ok(mode, path).lines)

    def test_absolute_and_relative_paths(self):
        c = next(c for c in CASES if c["name"] == "visible/late")
        for label, path in (("relative", "tests/cover/visible/late.txt"),
                            ("absolute", os.path.join(fresh_repo(), "tests", "cover", "visible", "late.txt"))):
            with self.subTest(path=label):
                self.check_against_golden(c, "delay", self.run_ok("delay", path).lines)

    def test_input_names(self):
        # names are any whitespace-free tokens
        text = (".inputs A_1 b.2 c-3\n.arrival c-3 2\n.node N[0] AND2 A_1 b.2\n"
                ".node x/y INV N[0]\n.node out AND2 x/y c-3\n.root out\n")
        path = write_case(text, "names")
        for mode in ("map", "delay"):
            with self.subTest(mode=mode):
                lines = self.run_ok(mode, path).lines
                check_cover(text, lines, mode)


# ------------------------------------------------------------------ 5. stdout and determinism

class T5Output(CoverTestCase):
    def test_stdout_only_has_results(self):
        c = next(c for c in CASES if c["name"] == "visible/aoi21")
        r = self.run_ok("map", case_path(c))
        self.assertEqual(r.out.replace("\r\n", "\n"), "\n".join(r.lines) + "\n",
                         "extra blank lines or spacing on stdout")
        self.assertEqual(r.err.strip(), "", "run.py wrote to stderr")

    def test_same_output_for_any_hash_seed(self):
        # Python randomises set/dict-of-str order per process unless PYTHONHASHSEED is set
        picks = [c for c in CASES if c["source"] in ("visible", "my_tests")] + \
                [c for c in CASES if c["name"].startswith(("gen/xor_heavy", "gen/thirty"))][:8]
        for c in picks:
            path = case_path(c)
            for mode in ("map", "delay"):
                outs = {tuple(self.run_ok(mode, path, env={"PYTHONHASHSEED": s}).lines)
                        for s in ("0", "1", "2", "12345")}
                with self.subTest(case=c["name"], mode=mode):
                    self.assertEqual(len(outs), 1, "output depends on the hash seed")


# ------------------------------------------------------------------ 6. draw

def load_grade_module():
    spec = importlib.util.spec_from_file_location("grade", os.path.join(fresh_repo(), "grade.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class T6Draw(CoverTestCase):
    def test_draw_svg(self):
        grade = load_grade_module()
        picks = [c for c in CASES if c["source"] in ("visible", "my_tests", "edge")] + \
                [c for c in CASES if c["name"].startswith("gen/medium")][:5]
        for c in picks:
            inp = case_path(c)
            for mode in ("map", "delay"):
                with self.subTest(case=c["name"], mode=mode):
                    mapping = self.run_ok(mode, inp).out
                    mpath = write_case(mapping, c["name"] + "_" + mode + ".map")
                    r = self.run_ok("draw", inp, mpath)
                    labels = set(parse_aig(c["text"])[2])
                    ok, msg = grade.check_svg(r.out, len(labels), labels)
                    self.assertTrue(ok, msg)
                    area = next(l.split()[1] for l in mapping.splitlines() if l.startswith("AREA"))
                    self.assertRegex(r.out, rf"(?<!\d){area}(?!\d)", "total area not shown")


# ------------------------------------------------------------------ 7. speed

def random_tree(n_nodes, n_inputs, seed, xor=0.3, arrivals=True):
    rng = random.Random(seed)
    ins = [f"i{k}" for k in range(n_inputs)]
    out, cnt = [], [0]

    def new(typ, *kids):
        cnt[0] += 1
        name = f"n{cnt[0]}"
        out.append(f".node {name} {typ} {' '.join(kids)}")
        return name

    def sh(a, b):
        return (a, b) if rng.random() < .5 else (b, a)

    def build(budget):
        # explicit stack would be nicer; budget-splitting keeps depth ~ log for AND2 trees,
        # but INV chains are linear, so cap them
        if budget <= 0:
            return rng.choice(ins)
        r = rng.random()
        if r < xor and budget >= 7:
            a, b = rng.sample(ins, 2)
            h1 = new("AND2", *sh(a, new("INV", b)))
            h2 = new("AND2", *sh(new("INV", a), b))
            x = new("AND2", *sh(new("INV", h1), new("INV", h2)))
            return new("INV", x) if rng.random() < .5 else x
        if r < 0.55:
            return new("INV", build(budget - 1))
        k = rng.randint(0, budget - 1)
        return new("AND2", build(k), build(budget - 1 - k))

    sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))
    root = build(n_nodes)
    if root in ins:
        root = new("INV", root)
    arr = [f".arrival {i} {rng.randint(0, 9)}" for i in ins if arrivals and rng.random() < .5]
    return "\n".join([f".inputs {' '.join(ins)}"] + arr + out + [f".root {root}"]) + "\n"


def deep_chain(n):
    """Long INV/AND2 spine: recursion-depth and stack-size check."""
    lines, prev = [".inputs a b", ".arrival a 3"], "a"
    for i in range(1, n + 1):
        if i % 3 == 0:
            lines.append(f".node n{i} AND2 {prev} b")
        else:
            lines.append(f".node n{i} INV {prev}")
        prev = f"n{i}"
    return "\n".join(lines + [f".root {prev}"]) + "\n"


class T7Speed(CoverTestCase):
    LIMIT = GRADER_TIMEOUT / 4  # stay well inside the grader's 120 s

    def check_big(self, text, name):
        path = write_case(text, name)
        for mode in ("map", "delay"):
            with self.subTest(case=name, mode=mode):
                r = self.run_ok(mode, path)
                self.assertLess(r.seconds, self.LIMIT, f"{mode} took {r.seconds:.1f}s")
                check_cover(text, r.lines, mode)

    def test_large_random_trees(self):
        sizes = [500, 2000] if FAST else [500, 2000, 5000]
        for n in sizes:
            self.check_big(random_tree(n, 8, seed=n), f"random_{n}")

    def test_xor_dense_tree_with_many_arrival_times(self):
        self.check_big(random_tree(1500, 6, seed=7, xor=0.8), "xor_dense_1500")

    def test_deep_chain(self):
        self.check_big(deep_chain(3000 if not FAST else 1000), "deep_chain")


# ------------------------------------------------------------------ 8. program rules

class T8ProgramRules(unittest.TestCase):
    FILES = ["run.py"] + [os.path.join("src", f) for f in sorted(os.listdir(os.path.join(REPO, "src")))
                          if f.endswith(".py")]

    def sources(self):
        for rel in self.FILES:
            with open(os.path.join(fresh_repo(), rel), encoding="utf-8") as f:
                yield rel, f.read()

    def test_standard_library_only(self):
        local = {"src"} | {os.path.splitext(f)[0] for f in os.listdir(os.path.join(REPO, "src"))}
        for rel, src in self.sources():
            for node in ast.walk(ast.parse(src)):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module]
                for n in names:
                    top = n.split(".")[0]
                    with self.subTest(file=rel, module=n):
                        self.assertTrue(top in sys.stdlib_module_names or top in local,
                                        f"{rel} imports {n}, which is not in the standard library")

    def test_python_3_10_syntax(self):
        for rel, src in self.sources():
            with self.subTest(file=rel):
                ast.parse(src, filename=rel, feature_version=(3, 10))

    def test_required_files_tracked(self):
        tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                                 text=True, check=True).stdout.split("\n")
        for f in ("run.py", "src/cover.py", "src/draw.py"):
            with self.subTest(file=f):
                self.assertIn(f, tracked, f"{f} is not committed; the grader would not see it")


if __name__ == "__main__":
    unittest.main(verbosity=2)
