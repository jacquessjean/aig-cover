"""Regression tests for the four review issues.

    python tests/test_fixes.py            # tests the working tree (tracked files only)
    COVER_TEST_HEAD=1 python tests/test_fixes.py   # tests the last commit, via git clone

Every test runs run.py in a throwaway copy of the repository that holds only the
files git tracks, the way the grader sees a fresh clone, so nothing left over in
your working folder (tests/my_tests/out, __pycache__, ...) can hide a failure.

1. Fresh clone: run.py must not write files or need folders git doesn't track.
2. Signature tie-break: equal-area covers are decided by the smaller signature.
3. XOR2/XNOR2 must match in every AND2 input order.
4. '#' starts a comment anywhere on a line.
"""
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 30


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


class FreshRepo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="cover_test_")
        cls.sub = os.path.join(cls.tmp, "repo")
        os.makedirs(cls.sub)
        make_fresh_copy(cls.sub)
        # worst case for issue 1: the output folder does not exist
        shutil.rmtree(os.path.join(cls.sub, "tests", "my_tests", "out"), ignore_errors=True)
        cls.case_dir = os.path.join(cls.tmp, "cases")
        os.makedirs(cls.case_dir)
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_py(self, mode, path):
        p = subprocess.run([sys.executable, "run.py", mode, path], cwd=self.sub,
                           capture_output=True, text=True, timeout=TIMEOUT)
        if p.returncode != 0:
            err = (p.stderr.strip().splitlines() or ["(no stderr)"])[-1]
            self.fail(f"run.py {mode} {path} exited {p.returncode}: {err}")
        return [l.rstrip() for l in p.stdout.strip().splitlines()]

    def run_text(self, mode, text):
        type(self).n += 1
        path = os.path.join(self.case_dir, f"case{self.n}.txt")
        with open(path, "w") as f:
            f.write(text)
        return self.run_py(mode, path)


# ------------------------------------------------------------------ issue 1

class Issue1FreshClone(FreshRepo):
    def visible_cases(self):
        """(id, cmd, input, expected) for every visible exact-check case in the manifest."""
        with open(os.path.join(self.sub, "tests", "manifest.json")) as f:
            man = json.load(f)["cover"]
        out = []
        for c in man.get("core", []) + man.get("full", []):
            if c.get("check") == "exact" and not c.get("hidden") and c["cmd"] in ("map", "delay"):
                out.append((c["id"], c["cmd"], c["input"], c["expected"]))
        self.assertTrue(out, "no visible cases found in tests/manifest.json")
        return out

    def expected(self, rel):
        with open(os.path.join(self.sub, "tests", "cover", rel)) as f:
            return [l.rstrip() for l in f.read().strip().splitlines()]

    def test_visible_cases_relative_path(self):
        for cid, cmd, inp, exp in self.visible_cases():
            with self.subTest(case=cid):
                got = self.run_py(cmd, "tests/cover/" + inp)
                self.assertEqual(got, self.expected(exp))

    def test_visible_cases_absolute_path(self):
        for cid, cmd, inp, exp in self.visible_cases():
            with self.subTest(case=cid):
                path = os.path.join(self.sub, "tests", "cover", *inp.split("/"))
                self.assertEqual(self.run_py(cmd, path), self.expected(exp))

    def test_both_modes_run_on_every_visible_input(self):
        for cid, _, inp, _ in self.visible_cases():
            for cmd in ("map", "delay"):
                with self.subTest(case=cid, mode=cmd):
                    got = self.run_py(cmd, "tests/cover/" + inp)
                    head = "DELAY " if cmd == "delay" else "AREA "
                    self.assertTrue(got and got[0].startswith(head), got)

    def test_writes_no_files(self):
        self.run_py("map", "tests/cover/visible/nand2.txt")
        self.run_py("delay", "tests/cover/visible/nand2.txt")
        self.assertFalse(os.path.exists(os.path.join(self.sub, "tests", "my_tests", "out")),
                         "run.py created tests/my_tests/out; the grader only reads stdout")


# ------------------------------------------------------------------ issue 2

def mirror(text):
    """Swap the operands of every AND2, so the match order flips."""
    out = []
    for line in text.splitlines():
        p = line.split()
        if len(p) == 5 and p[0] == ".node" and p[2] == "AND2":
            p[3], p[4] = p[4], p[3]
            line = " ".join(p)
        out.append(line)
    return "\n".join(out) + "\n"


# Each case has an equal-area tie between covers with different signatures. The
# expected output is the same for every AND2 operand order, so only the signature
# rule decides it, not which match was seen first.
AREA_TIES = [
    (""".inputs i0 i1 i2
.arrival i1 1
.node n1 INV i1
.node n2 AND2 i0 n1
.node n3 INV n2
.node n4 INV n3
.node n5 AND2 i0 n4
.node n6 AND2 i0 i2
.node n7 AND2 n5 n6
.node n8 INV n7
.root n8
""", ["AREA 15", "AND2 n6", "INV n1", "INV n4", "NAND2 n3", "NAND3 n8"]),
    (""".inputs i0 i1
.arrival i1 4
.node n1 INV i0
.node n2 AND2 i1 n1
.node n3 AND2 n2 i1
.node n4 INV n3
.node n5 AND2 n4 i0
.node n6 AND2 i1 i1
.node n7 AND2 n5 n6
.node n8 INV n7
.node n9 INV n8
.root n9
""", ["AREA 16", "AND2 n6", "INV n1", "INV n9", "NAND3 n4", "NAND3 n8"]),
    (""".inputs i0 i1 i2
.node n1 INV i0
.node n2 AND2 i0 n1
.node n3 AND2 i2 n2
.node n4 AND2 n3 i2
.node n5 AND2 i0 i0
.node n6 INV i2
.node n7 AND2 n5 n6
.node n8 AND2 n4 n7
.node n9 INV n8
.node n10 AND2 i0 n9
.root n10
""", ["AREA 28", "AND2 n10", "AND2 n2", "AND2 n3", "AND2 n4", "AND2 n5", "INV n1",
      "INV n6", "NAND3 n9"]),
    (""".inputs i0 i1 i2
.arrival i0 3
.node n1 AND2 i1 i0
.node n2 AND2 n1 i2
.node n3 AND2 i0 i2
.node n4 AND2 n2 n3
.node n5 INV n4
.root n5
""", ["AREA 12", "AND2 n1", "AND2 n3", "NAND3 n5"]),
]

DELAY_TIES = [
    (""".inputs i0 i1
.arrival i0 4
.arrival i1 1
.node n1 INV i1
.node n2 INV i1
.node n3 INV n2
.node n4 AND2 n1 n3
.node n5 INV n4
.node n6 AND2 i1 n5
.node n7 INV n6
.node n8 INV n7
.root n8
""", ["DELAY 5", "AREA 8", "INV n2", "INV n8", "OAI21 n7"]),
    (""".inputs i0 i1
.arrival i0 5
.arrival i1 4
.node n1 AND2 i0 i1
.node n2 INV n1
.node n3 AND2 n2 i0
.node n4 INV n3
.node n5 AND2 i1 n4
.node n6 AND2 i1 i1
.node n7 AND2 n5 n6
.root n7
""", ["DELAY 11", "AREA 18", "AND2 n5", "AND2 n6", "AND2 n7", "NAND2 n2", "NAND2 n4"]),
    (""".inputs i0 i1
.arrival i1 1
.node n1 AND2 i1 i1
.node n2 AND2 i1 i1
.node n3 INV n2
.node n4 INV n3
.node n5 INV n4
.node n6 AND2 n1 n5
.node n7 INV n6
.node n8 AND2 n7 i1
.root n8
""", ["DELAY 7", "AREA 18", "AND2 n1", "AND2 n8", "INV n4", "INV n5", "NAND2 n3",
      "NAND2 n7"]),
    (""".inputs i0 i1
.node n1 AND2 i1 i1
.node n2 INV n1
.node n3 AND2 n2 i0
.node n4 INV n3
.node n5 AND2 n4 i0
.root n5
""", ["DELAY 4", "AREA 10", "AND2 n5", "NAND2 n2", "NAND2 n4"]),
]


class Issue2SignatureTieBreak(FreshRepo):
    def check(self, mode, cases):
        for k, (text, exp) in enumerate(cases):
            for label, t in (("as written", text), ("AND2 operands swapped", mirror(text))):
                with self.subTest(case=k + 1, order=label):
                    self.assertEqual(self.run_text(mode, t), exp)

    def test_area_ties(self):
        self.check("map", AREA_TIES)

    def test_delay_ties(self):
        self.check("delay", DELAY_TIES)


# Delay-mode ties between covers whose signatures differ deeper in the tree, e.g.
# ...NAND3(AND2(),INV())... vs ...NAND3(AND2(INV()))...; they need each child's
# full signature, with primary inputs contributing nothing. Each case was checked to
# have exactly one optimal set of cells (no tie the handout's rule leaves open).
DELAY_DEEP_TIES = [
    (""".inputs i0 i1
.arrival i1 2
.node n1 INV i0
.node n2 INV n1
.node n3 AND2 i1 i0
.node n4 INV i1
.node n5 AND2 i0 n4
.node n6 AND2 n3 n5
.node n7 INV n6
.node n8 AND2 i0 i1
.node n9 INV i1
.node n10 INV i0
.node n11 AND2 n9 n10
.node n12 AND2 n8 n11
.node n13 INV i1
.node n14 AND2 n12 n13
.node n15 AND2 n7 n14
.node n16 AND2 i1 i1
.node n17 INV n16
.node n18 INV n17
.node n19 AND2 i0 i0
.node n20 INV n19
.node n21 AND2 n18 n20
.node n22 AND2 i0 i0
.node n23 AND2 n21 n22
.node n24 INV n23
.node n25 AND2 n15 n24
.node n26 INV n25
.node n27 AND2 n2 n26
.root n27
""", ['DELAY 12', 'AREA 48', 'AND2 n12', 'AND2 n14', 'AND2 n15', 'AND2 n3', 'AND2 n8', 'AOI21 n21', 'AOI21 n27', 'INV n1', 'INV n13', 'INV n4', 'NAND2 n17', 'NAND3 n24', 'NAND3 n7', 'NOR2 n11']),
    (""".inputs i0 i1
.arrival i0 3
.node n1 INV i0
.node n2 AND2 i1 n1
.node n3 INV i1
.node n4 AND2 i0 n3
.node n5 INV n2
.node n6 INV n4
.node n7 AND2 n6 n5
.node n8 INV i0
.node n9 AND2 i0 i0
.node n10 AND2 n8 n9
.node n11 INV n10
.node n12 INV n11
.node n13 AND2 n7 n12
.node n14 INV n13
.node n15 INV i0
.node n16 AND2 n14 n15
.node n17 AND2 i0 i1
.node n18 AND2 i1 i0
.node n19 INV n18
.node n20 AND2 n17 n19
.node n21 AND2 i1 i0
.node n22 AND2 n20 n21
.node n23 INV n22
.node n24 AND2 n16 n23
.node n25 INV n24
.root n25
""", ['DELAY 10', 'AREA 38', 'AND2 n17', 'AND2 n21', 'AOI21 n16', 'INV n12', 'INV n8', 'NAND2 n19', 'NAND2 n25', 'NAND3 n11', 'NAND3 n23', 'XNOR2 n7']),
]

DELAY_SAME_ARRIVAL = [
    (""".inputs i0 i1
.arrival i1 5
.node n1 AND2 i1 i1
.node n2 AND2 n1 i0
.node n3 INV n2
.node n4 INV n3
.node n5 INV n4
.node n6 AND2 i0 i1
.node n7 INV n6
.node n8 AND2 i0 n7
.node n9 INV n8
.node n10 AND2 n5 n9
.root n10
""", ['DELAY 10', 'AREA 13', 'AOI21 n10', 'INV n4', 'NAND2 n7', 'NAND3 n3']),
    (""".inputs i0 i1
.arrival i0 1
.node n1 AND2 i1 i0
.node n2 INV n1
.node n3 AND2 i0 n2
.node n4 INV n3
.node n5 INV i0
.node n6 AND2 i1 n5
.node n7 INV n6
.node n8 INV n7
.node n9 INV n8
.node n10 INV n9
.node n11 AND2 n4 n10
.root n11
""", ['DELAY 7', 'AREA 16', 'AOI21 n11', 'INV n5', 'INV n8', 'INV n9', 'NAND2 n2', 'NAND2 n7']),
]


class Issue2bDelaySignatureDeep(FreshRepo):
    def test_delay_deep_signature_ties(self):
        for k, (text, exp) in enumerate(DELAY_DEEP_TIES):
            for label, t in (("as written", text), ("AND2 operands swapped", mirror(text))):
                with self.subTest(case=k + 1, order=label):
                    self.assertEqual(self.run_text("delay", t), exp)

    def test_delay_one_entry_per_arrival(self):
        # Not a tie-break: a node ends up with two entries for the same arrival time,
        # and the root takes the costlier one, so AREA is too high.
        for k, (text, exp) in enumerate(DELAY_SAME_ARRIVAL):
            for label, t in (("as written", text), ("AND2 operands swapped", mirror(text))):
                with self.subTest(case=k + 1, order=label):
                    self.assertEqual(self.run_text("delay", t), exp)


# ------------------------------------------------------------------ issue 3

def xor_tree(order, root_inv=True, second_b="b"):
    """The xor2.txt tree with each of its three AND2s in either operand order."""
    s1, s2, s3 = order
    n1 = "a i1" if s1 else "i1 a"
    n2 = f"i3 {second_b}" if s2 else f"{second_b} i3"
    n3 = "i2 i4" if s3 else "i4 i2"
    t = (".inputs a b c\n.node i1 INV b\n"
         f".node n1 AND2 {n1}\n.node i2 INV n1\n.node i3 INV a\n"
         f".node n2 AND2 {n2}\n.node i4 INV n2\n.node n3 AND2 {n3}\n")
    return t + (".node r INV n3\n.root r\n" if root_inv else ".root n3\n")


ORDERS = list(itertools.product([0, 1], repeat=3))


class Issue3XorOrders(FreshRepo):
    def test_xor2_all_orders(self):
        for o in ORDERS:
            with self.subTest(order=o):
                t = xor_tree(o)
                self.assertEqual(self.run_text("map", t), ["AREA 8", "XOR2 r"])
                self.assertEqual(self.run_text("delay", t), ["DELAY 3", "AREA 8", "XOR2 r"])

    def test_xnor2_all_orders(self):
        for o in ORDERS:
            with self.subTest(order=o):
                t = xor_tree(o, root_inv=False)
                self.assertEqual(self.run_text("map", t), ["AREA 8", "XNOR2 n3"])
                self.assertEqual(self.run_text("delay", t), ["DELAY 3", "AREA 8", "XNOR2 n3"])

    def test_xor2_same_input_twice(self):
        # Handout: a repeated variable must bind the same signal each time, but a and b
        # may bind the same signal too (as AND2 i1 i1 is a legal AND2). XOR2(i0, i0) is a
        # match. Found by the random checker, not part of the original review.
        for o in ORDERS:
            s1, s2, s3 = o
            t = (".inputs i0 i1\n.node n1 INV i0\n"
                 f".node n2 AND2 {'n1 i0' if s1 else 'i0 n1'}\n.node n3 INV i0\n"
                 f".node n4 AND2 {'i0 n3' if s2 else 'n3 i0'}\n.node n5 INV n2\n.node n6 INV n4\n"
                 f".node n7 AND2 {'n5 n6' if s3 else 'n6 n5'}\n.node n8 INV n7\n.root n8\n")
            with self.subTest(order=o):
                self.assertEqual(self.run_text("map", t), ["AREA 8", "XOR2 n8"])
                self.assertEqual(self.run_text("delay", t), ["DELAY 3", "AREA 8", "XOR2 n8"])

    def test_no_false_xor_with_different_inputs(self):
        # The second half uses c instead of b, so this is not an XOR. Only the area
        # and the absence of XOR2/XNOR2 are checked: the XNOR-shaped one has two
        # covers with the same signature, which the handout's rule leaves undecided.
        for root_inv, area in ((True, "AREA 13"), (False, "AREA 12")):
            for o in ORDERS:
                with self.subTest(root_inv=root_inv, order=o):
                    got = self.run_text("map", xor_tree(o, root_inv, "c"))
                    self.assertEqual(got[0], area)
                    cells = {l.split()[0] for l in got[1:]}
                    self.assertFalse(cells & {"XOR2", "XNOR2"}, got)

    def test_no_false_xor_with_inputs_in_wrong_places(self):
        # Only a and b appear, but the second half is AND2(INV b, a) instead of
        # AND2(INV a, b): that is NOT(a AND NOT b), not an XOR. Having two distinct
        # leaves is not enough; each variable must sit at its own leaves.
        for root_inv, area in ((True, "AREA 13"), (False, "AREA 12")):
            for s1, s2, s3 in ORDERS:
                t = (".inputs a b\n.node i1 INV b\n"
                     f".node n1 AND2 {'a i1' if s1 else 'i1 a'}\n.node i2 INV n1\n.node i3 INV b\n"
                     f".node n2 AND2 {'i3 a' if s2 else 'a i3'}\n.node i4 INV n2\n"
                     f".node n3 AND2 {'i2 i4' if s3 else 'i4 i2'}\n")
                t += ".node r INV n3\n.root r\n" if root_inv else ".root n3\n"
                with self.subTest(root_inv=root_inv, order=(s1, s2, s3)):
                    got = self.run_text("map", t)
                    self.assertEqual(got[0], area)
                    cells = {l.split()[0] for l in got[1:]}
                    self.assertFalse(cells & {"XOR2", "XNOR2"}, got)


# ------------------------------------------------------------------ issue 4

COMMENTED = """.inputs a b # two inputs
.arrival a 2 # a is late
# full-line comment
   # indented comment
.node i1 INV b # invert b
.node n1 AND2 a i1#no space before the hash
.node i2 INV n1
.node i3 INV a
.node n2 AND2 i3 b # .node bogus AND2 a b
.node i4 INV n2
.node n3 AND2 i2 i4
.node r INV n3
.root r # the output
"""


class Issue4InlineComments(FreshRepo):
    def test_inputs_comment(self):
        t = ".inputs a b # two inputs\n.node n1 AND2 a b\n.node r INV n1\n.root r\n"
        self.assertEqual(self.run_text("map", t), ["AREA 3", "NAND2 r"])

    def test_comments_everywhere(self):
        self.assertEqual(self.run_text("map", COMMENTED), ["AREA 8", "XOR2 r"])
        self.assertEqual(self.run_text("delay", COMMENTED), ["DELAY 5", "AREA 8", "XOR2 r"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
