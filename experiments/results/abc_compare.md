# Experiment 2: our DP vs. ABC (same 9 cells, same trees)

Area baseline: the minimum tree-cover area, run.py map (dp_area) = Pareto (checked
on every tree). Gap: % more area than that. Negative: ABC is smaller.
Delay baseline: run.py delay (the Pareto DP).

## Fixed trees, area

| case | nodes | ANDs tree / strash | min area (DP = Pareto) | abc_map_a | abc_amap | abc_map | abc_dch_map |
|---|---|---|---|---|---|---|---|
| aoi21 | 4 | 2 / 2 | 4 | 4 | 4 | 4 | 4 |
| late | 10 | 4 / 4 | 11 | 14 | 11 | 14 | 14 |
| nand2 | 2 | 1 / 1 | 3 | 3 | 3 | 3 | 3 |
| nor2 | 3 | 1 / 1 | 3 | 3 | 3 | 3 | 3 |
| notxor | 8 | 3 / 3 | 13 | 11 | 11 | 13 | 13 |
| xor2 | 8 | 3 / 3 | 8 | 8 | 8 | 8 | 8 |
| notxor_2 | 8 | 3 / 1 | 13 | 5 | 5 | 5 | 5 |
| test_500_nodes | 500 | 279 / 225 | 972 | 538 | 595 | 548 | 0 |
| test_area_1 | 29 | 13 / 13 | 32 | 37 | 33 | 37 | 31 |
| test_area_2 | 44 | 19 / 19 | 50 | 52 | 47 | 55 | 55 |
| test_delay_1 | 6 | 2 / 2 | 4 | 4 | 4 | 4 | 4 |
| test_delay_2 | 11 | 4 / 4 | 10 | 12 | 10 | 18 | 18 |
| test_delay_3 | 23 | 9 / 9 | 23 | 23 | 25 | 27 | 27 |
| test_delay_bt | 8 | 3 / 3 | 10 | 11 | 9 | 11 | 2 |
| test_map_xor | 8 | 3 / 3 | 8 | 8 | 8 | 8 | 8 |
| test_match_1 | 4 | 3 / 3 | 8 | 8 | 8 | 11 | 11 |
| test_match_2 | 38 | 17 / 17 | 40 | 49 | 41 | 49 | 49 |
| test_xor_xnor | 18 | 7 / 7 | 24 | 22 | 24 | 24 | 24 |


## Random trees, area (mean % over the minimum; worst)

| nodes | trees | constant | ANDs merged by strash | abc_map_a | abc_amap | abc_map | abc_dch_map |
|---|---|---|---|---|---|---|---|
| 10 | 5 | 3 | 0 | -36.6 (-52.4) | -24.2 (-33.3) | -36.5 (-61.9) | -91.6 (-100.0) |
| 25 | 5 | 1 | 7 | -28.9 (-47.7) | -27.7 (-41.5) | -27.1 (-46.2) | -59.9 (-100.0) |
| 50 | 5 | 4 | 51 | -58.1 (-100.0) | -51.2 (-100.0) | -58.2 (-100.0) | -99.6 (-100.0) |
| 100 | 5 | 2 | 74 | -58.5 (-97.2) | -45.2 (-68.5) | -58.6 (-97.2) | -93.2 (-100.0) |
| 250 | 5 | 4 | 133 | -50.0 (-64.5) | -42.6 (-54.0) | -49.3 (-63.7) | -98.9 (-100.0) |
| 500 | 5 | 5 | 701 | -65.6 (-100.0) | -62.4 (-100.0) | -65.0 (-100.0) | -100.0 (-100.0) |
| 1000 | 5 | 3 | 2276 | -86.8 (-100.0) | -86.0 (-100.0) | -86.7 (-100.0) | -99.3 (-100.0) |
| 2000 | 5 | 5 | 3722 | -76.0 (-96.6) | -74.1 (-96.0) | -76.0 (-96.5) | -100.0 (-100.0) |


## Random trees, delay mode (mean root delay; mean % area vs. run.py delay's area, worst in brackets)

ABC's covers usually have a different (smaller) delay than run.py delay's, so these areas are not at equal delay.

| nodes | run.py delay | abc_map | abc_dch_map | abc_map: % area vs. run.py delay's area | abc_dch_map: % area vs. run.py delay's area |
|---|---|---|---|---|---|
| 10 | 8.0 | 5.0 | 1.0 | -38.8 (-66.7) | -92.6 (-100.0) |
| 25 | 9.8 | 7.4 | 4.0 | -28.9 (-46.2) | -61.0 (-100.0) |
| 50 | 15.4 | 7.8 | 0.2 | -58.2 (-100.0) | -99.6 (-100.0) |
| 100 | 18.8 | 10.0 | 3.0 | -59.2 (-97.2) | -93.4 (-100.0) |
| 250 | 25.6 | 17.4 | 1.0 | -49.6 (-64.2) | -98.9 (-100.0) |
| 500 | 35.2 | 16.8 | 0.0 | -65.2 (-100.0) | -100.0 (-100.0) |
| 1000 | 36.8 | 10.4 | 2.8 | -86.8 (-100.0) | -99.3 (-100.0) |
| 2000 | 42.8 | 27.6 | 0.0 | -76.0 (-96.5) | -100.0 (-100.0) |


## Trap trees, area (mean % over the minimum; worst)

| nodes | trees | constant | ANDs merged by strash | abc_map_a | abc_amap | abc_map | abc_dch_map |
|---|---|---|---|---|---|---|---|
| 20 | 5 | 0 | 0 | +13.0 (+15.0) | +5.0 (+5.0) | +13.0 (+15.0) | -9.0 (-65.0) |
| 40 | 5 | 0 | 4 | +17.0 (+20.0) | -2.0 (-12.5) | +17.0 (+20.0) | -14.0 (-57.5) |
| 100 | 5 | 1 | 10 | +2.0 (-20.4) | -3.5 (-6.8) | +4.3 (+11.7) | -61.9 (-100.0) |
| 250 | 5 | 0 | 57 | -3.9 (-15.4) | -6.1 (-9.1) | -3.5 (-11.8) | -83.3 (-88.2) |
| 500 | 5 | 1 | 234 | -15.5 (-17.6) | -16.2 (-17.6) | -14.7 (-16.6) | -93.2 (-100.0) |
| 1000 | 5 | 0 | 723 | -27.3 (-29.1) | -27.4 (-29.1) | -25.9 (-27.7) | -97.2 (-98.5) |
| 2000 | 5 | 5 | 1948 | -39.0 (-39.7) | -39.6 (-40.4) | -37.3 (-38.0) | -100.0 (-100.0) |


## Trap trees, delay mode (mean root delay; mean % area vs. run.py delay's area, worst in brackets)

ABC's covers usually have a different (smaller) delay than run.py delay's, so these areas are not at equal delay.

| nodes | run.py delay | abc_map | abc_dch_map | abc_map: % area vs. run.py delay's area | abc_dch_map: % area vs. run.py delay's area |
|---|---|---|---|---|---|
| 20 | 5.0 | 5.0 | 4.8 | +7.6 (+9.5) | -13.3 (-66.7) |
| 40 | 6.0 | 6.0 | 5.6 | +4.0 (+6.7) | -23.6 (-62.2) |
| 100 | 8.0 | 8.0 | 5.2 | -7.4 (-19.0) | -66.2 (-100.0) |
| 250 | 9.0 | 9.0 | 6.4 | -11.5 (-19.1) | -84.7 (-89.2) |
| 500 | 10.0 | 10.0 | 5.4 | -24.3 (-26.0) | -94.0 (-100.0) |
| 1000 | 11.0 | 11.0 | 6.4 | -34.1 (-35.7) | -97.6 (-98.7) |
| 2000 | 12.0 | 12.0 | 0.0 | -44.2 (-44.8) | -100.0 (-100.0) |


## Read-once trees, area (mean % over the minimum; worst)

| nodes | trees | constant | ANDs merged by strash | abc_map_a | abc_amap | abc_map | abc_dch_map |
|---|---|---|---|---|---|---|---|
| 10 | 5 | 0 | 0 | -18.6 (-28.0) | -17.7 (-28.0) | -18.6 (-28.0) | -19.1 (-28.0) |
| 25 | 5 | 0 | 0 | -8.1 (-13.0) | -9.5 (-17.6) | -5.7 (-12.2) | -7.5 (-15.7) |
| 50 | 5 | 0 | 0 | -21.4 (-30.5) | -17.6 (-27.5) | -19.1 (-27.5) | -15.6 (-22.8) |
| 100 | 5 | 0 | 0 | -19.3 (-22.7) | -19.0 (-26.7) | -17.8 (-21.6) | -18.6 (-21.6) |
| 250 | 5 | 0 | 0 | -17.3 (-20.8) | -16.9 (-19.6) | -16.6 (-20.2) | -16.7 (-19.1) |
| 500 | 5 | 0 | 0 | -16.8 (-19.3) | -16.6 (-19.4) | -16.6 (-19.3) | -17.2 (-18.6) |
| 1000 | 5 | 0 | 0 | -17.1 (-18.8) | -16.5 (-18.4) | -17.0 (-18.6) | -17.4 (-18.6) |
| 2000 | 5 | 0 | 0 | -17.5 (-18.8) | -16.9 (-18.3) | -17.4 (-18.8) | -18.3 (-19.2) |


## Read-once trees, delay mode (mean root delay; mean % area vs. run.py delay's area, worst in brackets)

ABC's covers usually have a different (smaller) delay than run.py delay's, so these areas are not at equal delay.

| nodes | run.py delay | abc_map | abc_dch_map | abc_map: % area vs. run.py delay's area | abc_dch_map: % area vs. run.py delay's area |
|---|---|---|---|---|---|
| 10 | 7.4 | 6.0 | 5.2 | -18.6 (-28.0) | -19.1 (-28.0) |
| 25 | 9.6 | 8.2 | 7.2 | -7.8 (-14.8) | -9.6 (-15.7) |
| 50 | 15.0 | 11.8 | 9.6 | -20.3 (-27.5) | -16.8 (-22.8) |
| 100 | 18.8 | 14.2 | 10.6 | -18.4 (-21.6) | -19.2 (-21.7) |
| 250 | 23.4 | 18.0 | 13.0 | -16.9 (-20.2) | -16.9 (-19.1) |
| 500 | 28.8 | 22.4 | 15.0 | -16.7 (-19.3) | -17.3 (-18.6) |
| 1000 | 33.4 | 26.4 | 17.2 | -17.2 (-18.6) | -17.6 (-18.7) |
| 2000 | 38.0 | 28.6 | 19.6 | -17.5 (-18.8) | -18.3 (-19.2) |


## Totals: all trees

|  |  |  |  |
|---|---|---|---|
| trees | 133 |  |  |
| function is constant (dch) | 35 |  |  |
| abc_map_a area vs minimum tree cover: smaller / same / larger | 103 | 8 | 22 |
| abc_amap area vs minimum tree cover: smaller / same / larger | 109 | 10 | 14 |
| abc_map area vs minimum tree cover: smaller / same / larger | 101 | 8 | 24 |
| abc_dch_map area vs minimum tree cover: smaller / same / larger | 112 | 10 | 11 |
| abc_map delay vs run.py delay (126 trees): faster / same / slower | 80 | 46 | 0 |
| abc_dch_map delay vs run.py delay (126 trees): faster / same / slower | 109 | 17 | 0 |


## Totals: Fixed trees

|  |  |  |  |
|---|---|---|---|
| trees | 18 |  |  |
| function is constant (dch) | 1 |  |  |
| abc_map_a area vs minimum tree cover: smaller / same / larger | 4 | 8 | 6 |
| abc_amap area vs minimum tree cover: smaller / same / larger | 5 | 10 | 3 |
| abc_map area vs minimum tree cover: smaller / same / larger | 2 | 8 | 8 |
| abc_dch_map area vs minimum tree cover: smaller / same / larger | 4 | 8 | 6 |
| abc_map delay vs run.py delay (11 trees): faster / same / slower | 1 | 10 | 0 |
| abc_dch_map delay vs run.py delay (11 trees): faster / same / slower | 2 | 9 | 0 |


## Totals: Random trees

|  |  |  |  |
|---|---|---|---|
| trees | 40 |  |  |
| function is constant (dch) | 27 |  |  |
| abc_map_a area vs minimum tree cover: smaller / same / larger | 40 | 0 | 0 |
| abc_amap area vs minimum tree cover: smaller / same / larger | 40 | 0 | 0 |
| abc_map area vs minimum tree cover: smaller / same / larger | 40 | 0 | 0 |
| abc_dch_map area vs minimum tree cover: smaller / same / larger | 40 | 0 | 0 |
| abc_map delay vs run.py delay (40 trees): faster / same / slower | 40 | 0 | 0 |
| abc_dch_map delay vs run.py delay (40 trees): faster / same / slower | 40 | 0 | 0 |


## Totals: Trap trees

|  |  |  |  |
|---|---|---|---|
| trees | 35 |  |  |
| function is constant (dch) | 7 |  |  |
| abc_map_a area vs minimum tree cover: smaller / same / larger | 20 | 0 | 15 |
| abc_amap area vs minimum tree cover: smaller / same / larger | 26 | 0 | 9 |
| abc_map area vs minimum tree cover: smaller / same / larger | 20 | 0 | 15 |
| abc_dch_map area vs minimum tree cover: smaller / same / larger | 29 | 1 | 5 |
| abc_map delay vs run.py delay (35 trees): faster / same / slower | 0 | 35 | 0 |
| abc_dch_map delay vs run.py delay (35 trees): faster / same / slower | 27 | 8 | 0 |


## Totals: Read-once trees

|  |  |  |  |
|---|---|---|---|
| trees | 40 |  |  |
| function is constant (dch) | 0 |  |  |
| abc_map_a area vs minimum tree cover: smaller / same / larger | 39 | 0 | 1 |
| abc_amap area vs minimum tree cover: smaller / same / larger | 38 | 0 | 2 |
| abc_map area vs minimum tree cover: smaller / same / larger | 39 | 0 | 1 |
| abc_dch_map area vs minimum tree cover: smaller / same / larger | 39 | 1 | 0 |
| abc_map delay vs run.py delay (40 trees): faster / same / slower | 39 | 1 | 0 |
| abc_dch_map delay vs run.py delay (40 trees): faster / same / slower | 40 | 0 | 0 |


wrote /home/jacques/work/dd2/aig-cover/experiments/results/abc_compare.csv
