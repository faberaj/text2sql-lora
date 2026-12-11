# Research log

Real dates. Each entry: what was asked, what was tried, what came out, and what decision changed.

## 2026-12-11 · Setup and pre-registration

- **Asked:** can a small model fine-tuned with LoRA write SQL that runs correctly on databases it never saw?
- **Tried:** downloaded Spider 1.0 from the official distribution and checked its SHA-256 against an independent re-host (they match). Built a training environment on an RTX 4060 (8 GB): Unsloth, PEFT, TRL, TensorBoard.
- **Came out:** 7,000 train, 1,034 dev and 2,147 test questions; 166 + 206 SQLite databases.
- **Decision:** wrote PREREGISTRATION.md before running any model, with the test set held out for a single final evaluation.

## 2026-12-11 · Evaluation harness and zero-shot baseline on dev

- **Asked:** how well does the base model (Qwen2.5-Coder-1.5B-Instruct, 4-bit) do with no fine-tuning?
- **Tried:** an execution-accuracy harness (read-only SQLite, 10 s timeout, multiset comparison, ordered only when the gold query has ORDER BY). Sanity check: all 1,034 dev gold queries run and match themselves.
- **Came out:** dev EX 54.8% (95% CI 51.8 to 57.8). 26.2% of the predictions do not run, and the most common errors are columns and tables that do not exist (schema linking). Weakest: set operations 26.2%, nested 36.1%, extra hard 37.0%.
- **Note:** my reimplementation of Spider hardness matches the official dev counts for easy (248) but not exactly for the rest (medium 473 vs 446, hard 151 vs 174, extra 162 vs 166). Hardness is a breakdown, not the decision metric.
- **Decision:** the first fine-tuning run targets schema linking: train on Spider train with the same prompt, loss only on the SQL.

## 2026-12-11 · Training check before the first full run

- **Asked:** does the training set reach the model the way the plan says?
- **Tried:** a 9-step smoke run, then inspected the processed dataset and one collated batch.
- **Came out:** the trainer reported 1,728 rows instead of 7,000, because packing was on by default: several examples were concatenated into 2,048-token sequences. In this environment there is no FlashAttention 2 or xFormers, so I could not confirm that attention stays inside each packed example. Separately, the loss mask is right: in a sample of 233 tokens, only the 13 SQL tokens carry loss.
- **Decision:** packing off and group_by_length on, so each example is its own sequence and padding stays low. No example exceeds 2,048 tokens (median 366, p99 1,814), so nothing is truncated.

## 2026-12-11 · First LoRA run on dev (r=16, lr 2e-4, 1 epoch, seed 3407)

- **Asked:** does one epoch of LoRA on Spider train help on unseen dev databases?
- **Tried:** LoRA r=16 on the attention and MLP projections, 18.5M trainable parameters (1.18%), 438 steps of 16 examples, 17 minutes on the RTX 4060. Final train loss 0.145.
- **Came out:** dev EX 66.7% (95% CI 63.8 to 69.5) against 54.8% for the base model: +11.9 points, paired 95% CI +9.0 to +14.9. Queries that fail to run fell from 26.2% to 11.6%. The biggest gains are set operations (26.2% to 50.0%), hard (45.7% to 64.9%) and nested queries (36.1% to 49.4%). Joins stay the weakest group (52.7%).
- **Caution:** this is dev, the selection set. The hypothesis is decided only on test, once.
- **Decision:** a small grid on dev (more epochs, higher rank, lower learning rate) before fixing the configuration for the three seeds.

## 2026-12-11 · Dev grid and the final configuration

- **Asked:** do more epochs, a higher rank or a lower learning rate beat the first run?
- **Tried:** three more runs on dev, seed 3407, everything else as in the first run.
- **Came out:**

  | Run | Dev EX (95% CI) | Fails to run | Train time | Train loss |
  |---|---|---|---|---|
  | r=16, lr 2e-4, 1 epoch | 66.7% (63.8 to 69.5) | 11.6% | 17 min | 0.145 |
  | r=16, lr 2e-4, 2 epochs | 67.8% (64.9 to 70.6) | 9.1% | 35 min | 0.102 |
  | r=32, lr 2e-4, 1 epoch | **68.0%** (65.2 to 70.8) | 9.4% | 18 min | 0.138 |
  | r=16, lr 1e-4, 1 epoch | 66.9% (64.0 to 69.7) | 12.6% | 17 min | 0.157 |

  Paired against the first run, r=32 is +1.3 points (95% CI -0.2 to +2.7), two epochs +1.1 (-1.1 to +3.1) and the lower learning rate +0.2 (-1.6 to +1.9). r=32 against two epochs: +0.2 (-1.8 to +2.2).
- **Reading:** the grid is flat. No change is clearly better than the first run, and the gaps are the size of what a different seed could move. What does move is the share of queries that fail to run: both the higher rank and the second epoch cut it from about 12% to about 9%, so the extra capacity goes mostly into valid schema references.
- **Correction to the pre-registration's data section:** test has 2,147 questions over **40** databases, not 206. The `test_database` folder holds 206 databases, but the test questions use 40 of them. None of the 40 appears in train or dev, so the held-out claim stands. All 2,147 test gold queries run (checked without any model).
- **Decision:** the final configuration is **r=32, lr 2e-4, 1 epoch**: the highest dev EX at half the cost of two epochs. It is fixed now, before any test run. The grid run is seed 3407; seeds 1 and 2 are trained with the same settings. Test is then generated once for the base model and the three seeds (scripts/final_runs.sh).

## 2026-12-11 · Error analysis on dev, and a second metric

- **Asked:** what does the chosen model (r=32, seed 3407) still get wrong on dev, and is every "wrong" really wrong?
- **Tried:** src/errors.py sorts each failure into the pre-registered categories with rules over the sqlglot parse and the two results. Then I read a fixed random sample of 40 failures and labeled each one (results/errors_dev_sample_r32.md). The rules agree with the reading on 34 of 40.
- **Came out:**
  - Failures fell from 467 to 331 of 1,034. Invalid SQL fell from 271 to 97, and in both models almost all of it is an unknown column (240 and 86).
  - In the 40 read by hand, 30 are clear model errors. 21 of those 30 are schema linking: an invented column or table (7), a wrong join or alias that breaks the query (4), a wrong join path (4) and a wrong table or column (6). The rest: aggregation (3), condition (3, two of them a value in the wrong case, 'Volvo' for 'volvo'), and a missing DISTINCT (3).
  - 10 of the 40 are not clear errors: 3 are the right rows with the columns in another order, 3 are problems in the gold or the comparison (a gold query that compares 'english' in lower case and returns nothing, a gold that returns a count when the question asks for a list, and the same ids returned as text by the gold and as integers by the prediction), and 4 are ambiguous questions where the prediction is a defensible reading.
- **Metric note:** the pre-registered metric counts a result with the columns in another order as wrong. The official Spider test-suite evaluation (Zhong et al., 2020) accepts any column order. I keep the pre-registered metric as the primary one, unchanged, and add the official rule as a secondary metric, reported next to it. On dev the secondary metric is 57.2% for the base and 70.2% for the chosen model; the paired gain is the same (+13.1 against +13.2). Both are added before any test run.
- **Next idea (not in this study):** two of the remaining error types point to the prompt, not the training: values in the wrong case and invented columns. Adding a few example values per column to the schema text is a known remedy. It would be a new, separately pre-registered comparison, not a change to this one.
