# Experiment 2: worked examples (our cover vs. ABC's netlist)

Area and delay with the project's cells; delay with every input at 0.

## s1_polarity

Polarity: f = !(a.b) . (c.d). AOI21 needs an INV above c.d, which the tree does not have.

```
.inputs a b c d
.node n1 AND2 a b
.node n2 INV n1
.node n3 AND2 c d
.node n4 AND2 n2 n3
.root n4
```

| method | area | delay | cells |
|---|---|---|---|
| run.py map | 11 | 4 | `n2 = NAND2(a, b); n3 = AND2(c, d); n4 = AND2(n2, n3)` |
| ABC strash; map -a | 7 | 3 | `new_n6 = NAND2(d, c); n4 = AOI21(b, a, new_n6)` |
| ABC strash; amap | 7 | 3 | `new_n6 = NAND2(c, d); n4 = AOI21(a, b, new_n6)` |
| ABC strash; map | 7 | 3 | `new_n6 = NAND2(d, c); n4 = AOI21(b, a, new_n6)` |
| ABC strash; dch; map | 7 | 3 | `new_n6 = NAND2(d, c); n4 = AOI21(b, a, new_n6)` |

AND nodes: 3 in the tree, 3 after strash.

## s2_double_inv

Double inversion: f = INV(INV(a.b)) . c = a.b.c. strash removes the INV pair.

```
.inputs a b c
.node n1 AND2 a b
.node n2 INV n1
.node n3 INV n2
.node n4 AND2 n3 c
.root n4
```

| method | area | delay | cells |
|---|---|---|---|
| run.py map | 9 | 4 | `n2 = NAND2(a, b); n3 = INV(n2); n4 = AND2(n3, c)` |
| ABC strash; map -a | 8 | 3 | `new_n5 = INV(c); new_n6 = NAND2(b, a); n4 = NOR2(new_n6, new_n5)` |
| ABC strash; amap | 6 | 3 | `new_n5 = NAND3(a, b, c); n4 = INV(new_n5)` |
| ABC strash; map | 8 | 3 | `new_n5 = INV(c); new_n6 = NAND2(b, a); n4 = NOR2(new_n6, new_n5)` |
| ABC strash; dch; map | 8 | 3 | `new_n5 = INV(c); new_n6 = NAND2(b, a); n4 = NOR2(new_n6, new_n5)` |

AND nodes: 2 in the tree, 2 after strash.

## s3_sharing

Sharing + factoring: f = !(a.b.c) . !(a.b.d) with a.b twice. strash builds a.b once; ABC then matches !(a.b.(c+d)) = OAI21. A tree cover pays for a.b twice.

```
.inputs a b c d
.node n1 AND2 a b
.node n2 AND2 n1 c
.node n3 INV n2
.node n4 AND2 a b
.node n5 AND2 n4 d
.node n6 INV n5
.node n7 AND2 n3 n6
.root n7
```

| method | area | delay | cells |
|---|---|---|---|
| run.py map | 12 | 4 | `n3 = NAND3(a, b, c); n6 = NAND3(a, b, d); n7 = AND2(n3, n6)` |
| ABC strash; map -a | 8 | 4 | `new_n6 = AND2(b, a); n7 = OAI21(d, c, new_n6)` |
| ABC strash; amap | 12 | 6 | `new_n6 = AND2(a, b); new_n7_1 = AND2(c, new_n6); n7 = AOI21(d, new_n6, new_n7_1)` |
| ABC strash; map | 8 | 4 | `new_n6 = AND2(b, a); n7 = OAI21(d, c, new_n6)` |
| ABC strash; dch; map | 14 | 3 | `new_n6 = AND2(b, a); new_n7_1 = INV(c); new_n8 = INV(d); new_n9 = NAND2(new_n8, new_n7_1); n7 = NAND2(new_n9, new_n6)` |

AND nodes: 5 in the tree, 4 after strash.

## s4_constant

Constant: f = (a.b) . (!a.c) = 0. strash does not see it (a and !a are in different ANDs); dch proves it.

```
.inputs a b c
.node n1 AND2 a b
.node n2 INV a
.node n3 AND2 n2 c
.node n4 AND2 n1 n3
.root n4
```

| method | area | delay | cells |
|---|---|---|---|
| run.py map | 14 | 5 | `n1 = AND2(a, b); n2 = INV(a); n3 = AND2(n2, c); n4 = AND2(n1, n3)` |
| ABC strash; map -a | 11 | 4 | `new_n5 = NAND2(b, a); new_n6 = INV(a); new_n7 = NAND2(c, new_n6); n4 = NOR2(new_n7, new_n5)` |
| ABC strash; amap | 11 | 6 | `new_n5 = INV(c); new_n6 = NOR2(a, new_n5); new_n7 = NAND3(a, b, new_n6); n4 = INV(new_n7)` |
| ABC strash; map | 11 | 4 | `new_n5 = NAND2(b, a); new_n6 = INV(a); new_n7 = NAND2(c, new_n6); n4 = NOR2(new_n7, new_n5)` |
| ABC strash; dch; map | 0 | 0 | `n4 = ZERO()` |

AND nodes: 3 in the tree, 3 after strash.

## late

DP wins on area: the exact tree cover is XNOR2 + NOR2 (area 11); ABC's map -a does not pick XNOR2 here (area 14); amap finds it. Inputs arrive late (c, e at 4, f at 2): every delay below uses those arrivals, but ABC mapped without them (its BLIF reader drops .arrival), so its delay mapping is not aimed at them.

```
.inputs c e f
.arrival c 4
.arrival e 4
.arrival f 2
.node n10 AND2 n08 n09
.node n09 INV n07
.node n08 INV e
.node n07 AND2 n03 n06
.node n06 INV n05
.node n05 AND2 n04 f
.node n04 INV c
.node n03 INV n02
.node n02 AND2 c n01
.node n01 INV f
.root n10
```

| method | area | delay | cells |
|---|---|---|---|
| run.py map | 11 | 9 | `n07 = XNOR2(c, f); n10 = NOR2(e, n07)` |
| run.py delay | 14 | 8 | `n01 = INV(f); n03 = NAND2(c, n01); n04 = INV(c); n06 = NAND2(n04, f); n10 = AOI21(e, n03, n06)` |
| ABC strash; map -a | 14 | 8 | `new_n5 = INV(f); new_n6 = NAND2(new_n5, c); new_n7 = INV(c); new_n8 = NAND2(f, new_n7); n10 = AOI21(new_n8, new_n6, e)` |
| ABC strash; amap | 11 | 9 | `new_n5 = XNOR2(c, f); n10 = NOR2(e, new_n5)` |
| ABC strash; map | 14 | 8 | `new_n5 = INV(f); new_n6 = NAND2(new_n5, c); new_n7 = INV(c); new_n8 = NAND2(f, new_n7); n10 = AOI21(new_n8, new_n6, e)` |
| ABC strash; dch; map | 14 | 8 | `new_n5 = NOR2(f, c); new_n6 = INV(e); new_n7 = NAND2(f, c); new_n8 = NAND2(new_n7, new_n6); n10 = NOR2(new_n8, new_n5)` |

AND nodes: 4 in the tree, 4 after strash.

## clean_10_s0

Read-once (no redundancy): ABC builds n4 = AOI21(i7, i6, NAND3(i5, !i4, i3)), reading the AND n5 as INV(INV(n5)); the tree cover pays for three AND2.

```
.inputs i0 i1 i2 i3 i4 i5 i6 i7
.node n0 AND2 n4 n1
.node n1 INV n2
.node n2 AND2 n3 i0
.node n3 AND2 i2 i1
.node n4 AND2 n8 n5
.node n5 AND2 i5 n6
.node n6 AND2 n7 i3
.node n7 INV i4
.node n8 INV n9
.node n9 AND2 i7 i6
.root n0
```

| method | area | delay | cells |
|---|---|---|---|
| run.py map | 25 | 9 | `n0 = AND2(n4, n1); n1 = NAND3(i2, i1, i0); n4 = AND2(n8, n5); n5 = AND2(i5, n6); n6 = AND2(n7, i3); n7 = INV(i4); n8 = NAND2(i7, i6)` |
| ABC strash; map -a | 18 | 7 | `new_n10 = INV(i4); new_n11 = NAND3(i5, new_n10, i3); new_n12 = AOI21(i7, i6, new_n11); new_n13 = NAND3(i2, i1, i0); n0 = AND2(new_n13, new_n12)` |
| ABC strash; amap | 18 | 7 | `new_n10 = INV(i4); new_n11 = NAND3(i3, new_n10, i5); new_n12 = AOI21(i6, i7, new_n11); new_n13 = NAND3(i1, i2, i0); n0 = AND2(new_n12, new_n13)` |
| ABC strash; map | 18 | 7 | `new_n10 = INV(i4); new_n11 = NAND3(i5, new_n10, i3); new_n12 = AOI21(i7, i6, new_n11); new_n13 = NAND3(i2, i1, i0); n0 = AND2(new_n13, new_n12)` |
| ABC strash; dch; map | 18 | 6 | `new_n10 = NAND3(i2, i1, i0); new_n11 = NAND2(i7, i6); new_n12 = AND2(i5, i3); new_n13 = NAND3(new_n12, new_n11, new_n10); n0 = NOR2(new_n13, i4)` |

AND nodes: 7 in the tree, 7 after strash.

