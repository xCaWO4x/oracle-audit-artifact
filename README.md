# Testing the Test Oracles of Enterprise Agents

## An Execution-Grounded Audit of EnterpriseOps-Gym

Jhih-ci Chao, Win Moe, and Aung San Khaing

This release accompanies the paper accepted at AGENTVERIFY 2027, an ICSE workshop.
It contains the audit decisions for 649 original tasks and the outcomes of 6,490
attempts from ten model configurations. You can recompute the reported scores,
sensitivity to task selection, intervals, and paired tests without running any models.

The corrected assertion census counts 143 lower-bound checks across 50 tasks.
The earlier review package also counted tasks with containment and upper-bound
comparisons, giving 54 tasks. This correction leaves the recorded SQL verdicts unchanged.

## Contents

| Path | Description |
|---|---|
| `data/tasks.csv` | The 649 pinned public task identifiers with domain, assertion count, and SHA-256 of each task configuration and seed database (dataset revision `c8e538eae8a6205294f0a86675fefdc1fac408f6`). |
| `data/dispositions.csv` | Audit disposition per task: `retained`, `screening_hold`, `review_excluded` or `unresolved`; primary review reason; reviewer confidence; mechanical screening flags (semicolon-separated, may overlap). |
| `data/outcomes.csv` | One row per saved attempt (6,490 rows): ten configurations on all 649 tasks. Recorded verdict, upstream-compatible verdict, error status, tool-call counts, termination, assertion counts, token counts, estimated usage, and the SHA-256 of the saved result. |
| `data/numeric_regrade.csv` | Original and type-coerced verdicts for the 190 attempts on the 19 numeric-string tasks, recomputed from the saved expected and actual values of each assertion. |
| `expected/corrections.json` | SQL verdict changes and the decomposition of the score change by exclusion category. |
| `expected/null_mutant.json` | Null-mutant results (all original assertions evaluated on the untouched seed of every task), zero-tool attempts, and the assertion census by comparison form. Per-assertion seed results are summarized, not included. |
| `expected/analysis.json` | The analysis output the paper's numbers were taken from. |
| `reproduce.py`, `statistics_lib.py` | Recomputation from the tables above; NumPy is the only dependency. |

## Run

```
pip install -r requirements.txt
python reproduce.py
```

The script prints the score table, the disposition table joined to outcomes, all
45 paired contrasts on retained originals,
ordering stability, the single-assertion failure share and usage estimates. It
checks the main results against the frozen reference values and exits with a nonzero status on a mismatch.

## What is not included

Task content, seed databases and tool servers are part of the public benchmark
release and are identified here by hash. Raw trajectories, worker execution
traces and review notes are excluded to protect participant privacy. Usage figures are estimates at recorded campaign
rates, not invoices.

## Citation and reuse

Please cite Jhih-ci Chao, Win Moe, and Aung San Khaing, *Testing the Test Oracles of Enterprise Agents: An Execution-Grounded Audit of EnterpriseOps-Gym*, AGENTVERIFY 2027, and the version of this artifact you used.

The authors license the Python code under [Apache 2.0](LICENSE) and their data tables, result summaries and documentation under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Both allow commercial reuse with attribution under their respective terms. The original EnterpriseOps-Gym benchmark remains subject to its own terms.
