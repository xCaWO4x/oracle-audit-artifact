# Anonymized artifact: Testing the Test Oracles of Enterprise Agents

This package lets a reviewer recompute the counts, rates, intervals and paired
tests reported in the paper from frozen tables. It contains no author, worker or
reviewer identities, no trajectories and no credentials.

## Contents

| Path | Description |
|---|---|
| `data/tasks.csv` | The 649 pinned public task identifiers with domain, assertion count, and SHA-256 of each task configuration and seed database (dataset revision `c8e538eae8a6205294f0a86675fefdc1fac408f6`). |
| `data/dispositions.csv` | Audit disposition per task: `retained`, `screening_hold`, `review_excluded` or `unresolved`; primary review reason; reviewer confidence; mechanical screening flags (semicolon-separated, may overlap). |
| `data/outcomes.csv` | One row per saved attempt (6,490 rows): ten configurations on all 649 tasks. Recorded verdict, upstream-compatible verdict, error status, tool-call counts, termination, assertion counts, token counts, estimated usage, and the SHA-256 of the saved result. |
| `data/numeric_regrade.csv` | Original and type-coerced verdicts for the 190 attempts on the 19 numeric-string tasks, recomputed from the saved expected and actual values of each assertion. |
| `expected/corrections.json` | Evaluator-only regrade counts and the decomposition of the score change by exclusion category. |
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
compares each value with `expected/analysis.json` and exits non-zero on a mismatch.

## What is not included

Task content, seed databases and tool servers are part of the public benchmark
release and are identified here by hash. Raw trajectories, worker execution
traces and review notes are withheld for the anonymous review period because
they require deidentification. Usage figures are estimates at recorded campaign
rates, not invoices.
