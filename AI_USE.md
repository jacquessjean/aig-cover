## AI Use

| Date | Model | Asked | Kept |
|---|---|---|---|
| 20/11 | Claude Sonnet 5.5 | Understand the handout and the concept to be implemented; help with structure and strategy. | Guidance |
| 21/11 | Gemini Hydrogen Thinking | Generate test cases with expected outputs to check if mapping works correctly. | Test cases and expected outputs |
| 23/11 | Gemini Hydrogen Thinking | Generate test cases and expected outputs for DP area mapping. | Test cases and expected outputs |
| 23/11 | Copilot | Generate `run.py` as an interface between `grade.py` and the modified `cover.py`; format my AI usage notes into a clean Markdown file. | `run.py` changed to suit my `cover.py` correctly, changes to wording in `AI_USE.md` |
| 03/12 | Claude Sonnet 5.5 | Write a test, then check my raw output on it to say whether it is correct or what is wrong. No code given, only my program's output. | Test case; hints on what was wrong, fixes written by me |
| 03/12 | Copilot (autocomplete) | Autocomplete while debugging and writing print statements. | Debug and print lines |
| 04/12 | Claude Opus 5.5, Claude Sonnet 5.5, Copilot SDK | Write `draw.py`, connect `draw.py` to `cover.py` and `run.py`. | Claude Sonnet 5.5 wrote `draw.py`, Copilot modified the `draw` command to run `draw.py` with the correct arguments. |
| 04/12 | Claude Opus 5.5 | Testing after the baseline part was done: pinpoint errors and things to fix before moving on. | List of errors to fix; fixes written by me |
| 05/12 | Claude Opus 5.5 (Claude Code), Gemini Hydrogen Thinking | List what remains of the project after the baseline, how to proceed, clarifications on what is done and what is left to do, help ideate on experiment design. | Plan for the remaining work |
| 05/12 | Claude Opus 5.5 (Claude Code) | Write the greedy and Pareto alternatives for the alternatives study in `experiments/`, and a 500-node test tree. | `common.py`: loading, cover scoring, random tree generator; `greedy.py`: largest-pattern-first and fastest-per-node greedy; `compare_greedy.py`: comparison against my DP; `README.md`, and `tests/my_tests/test_500_nodes.txt`. |
| 05/12 | Claude Opus 5.5 (Claude Code) | Generate trees where the delay DP alternative loses area to Pareto; make the plot axes say what each gap is measured against. | `common.trap_tree` (trap motif taken from my `test_match_2`), trap-tree families in `experiment1.py`, relabelled tables and `plot_exp1.py` panels, README section. |
| 05/12 | Claude Opus 5.5 (Claude Code), Gemini Hydrogen Thinking | Implement a two-pass slack-budgeted DP mapper (my specification) in `experiments/` and add it to the comparison, help understand and visualize the results. | `experiments/slack_dp.py`; slack DP columns and checks in `experiment1.py`; slack DP in the plots; README section. |
| 05/12 | Claude Opus 5.5 (Claude Code) | Run ABC on my inputs to compare with my mapper: write the 9 cells as a genlib library, convert each tree to BLIF, run ABC's mappers; add a test family without contradictions; help understand the results, clarify concepts, and make the plots readable. | `experiments/abc/lib9.genlib`; `experiments/abc_compare.py` (BLIF export, 4 ABC flows, `cec` check, area/delay recomputed from ABC's netlist, Pareto baseline check); `common.clean_tree` (read-once trees); `experiments/plot_abc.py`; `experiments/abc_showcase.py` and `experiments/showcase/` (small worked examples); README section "Experiment 2". |

