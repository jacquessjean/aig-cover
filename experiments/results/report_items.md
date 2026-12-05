## 1-2. late.txt

area mode: area 11, root arrival 9; cells ['NOR2', 'XNOR2']
timing mode: area 14, root arrival 8
25 legal covers, 20 distinct (area, arrival) pairs

| root arrival | minimum area |
|---|---|
| 8 | 14 |
| 9 | 11 |
| 10 | 15 |
| 11 | 15 |
| 12 | 20 |
| 13 | 25 |

## 3. One input order only (first pattern variant of each cell)

| tree | both orders | one order | cells, both | cells, one order |
|---|---|---|---|---|
| aoi21 | 4 | 7 | AOI21 | AND2 NOR2 |
| aoi21_mirror | 4 | 4 | AOI21 | AOI21 |
| test_500_nodes | 972 | 1017 | AND2x111 AOI21x5 INVx65 NAND2x30 NAND3x40 NOR2x4 OAI21 XNOR2x6 XOR2x8 | AND2x126 AOI21x7 INVx65 NAND2x43 NAND3x24 NOR2x6 XNOR2x7 XOR2x7 |
| test_area_1 | 32 | 42 | AND2 AOI21 NAND3 OAI21 XNOR2 XOR2 | AND2x3 INV NAND2x2 NOR2x2 XNOR2 XOR2 |
| test_area_2 | 50 | 66 | AND2 AOI21x3 INVx2 NAND3 NOR2x2 OAI21 XNOR2x2 | AND2x4 AOI21x3 INVx6 NAND2x3 NOR2x3 XNOR2 |
| test_delay_1 | 4 | 8 | OAI21 | INV NAND2 NOR2 |
| test_delay_2 | 10 | 13 | AOI21 INV OAI21 | AND2 INV NOR2 OAI21 |
| test_delay_3 | 23 | 26 | NAND2 OAI21 XNOR2 XOR2 | INVx2 NAND2x2 NAND3 OAI21 XOR2 |
| test_delay_bt | 10 | 11 | AND2 INV OAI21 | AOI21 INVx2 NAND2 |
| test_match_2 | 40 | 50 | AND2 NAND3x3 OAI21x2 XOR2x2 | AND2x2 INVx2 NAND2x3 NAND3x2 NOR2x3 OAI21 XNOR2 |

9 of 19 trees change.

## 4a. Run time (ms, best of 5, mean of 3 seeds), random trees, arrivals in [0, 6]

| nodes | run.py map | run.py delay | delay / map | mean points per node |
|---|---|---|---|---|
| 10 | 0.015 | 0.036 | 2.3 | 1.00 |
| 25 | 0.040 | 0.094 | 2.3 | 1.12 |
| 50 | 0.077 | 0.173 | 2.2 | 1.00 |
| 100 | 0.170 | 0.426 | 2.5 | 1.20 |
| 250 | 0.438 | 1.018 | 2.3 | 1.09 |
| 500 | 0.857 | 2.071 | 2.4 | 1.09 |
| 1000 | 1.877 | 4.356 | 2.3 | 1.10 |
| 2000 | 3.902 | 8.533 | 2.2 | 1.12 |

## 4b. 1000-node trees, wider input arrival ranges (run.py delay)

| arrivals in | mean points per node | max | µs per node |
|---|---|---|---|
| [0, 0] | 1.10 | 4 | 4.0 |
| [0, 2] | 1.10 | 4 | 4.6 |
| [0, 6] | 1.10 | 4 | 4.3 |
| [0, 12] | 1.11 | 4 | 4.0 |
| [0, 25] | 1.10 | 4 | 4.0 |
| [0, 50] | 1.10 | 4 | 4.2 |
| [0, 100] | 1.11 | 5 | 4.2 |
| [0, 200] | 1.11 | 5 | 4.1 |

