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

## 2026-12-11 · Test, once: H1 holds

- **Asked:** the pre-registered H1, on the 2,147 held-out test questions (40 databases never seen in training or dev).
- **Tried:** scripts/final_runs.sh, as committed before the run: seeds 1 and 2 of the fixed configuration, then one generation on test for the base model and the three seeds, then one scoring.
- **Came out:**

  | | Base | LoRA, 3 seeds (mean, sd) | Per seed |
  |---|---|---|---|
  | Test EX (primary) | 53.1% (51.0 to 55.2) | **65.7%** (sd 0.6) | 65.4, 66.4, 65.4 |
  | Gain, paired 95% CI | | **+12.6** (sd 0.6) | +12.2 (10.2 to 14.3), +13.3 (11.2 to 15.3), +12.2 (10.2 to 14.3) |
  | Test EX, any column order | 55.8% | 69.6% (sd 0.7) | 69.4, 70.3, 69.0 |
  | SQL that fails to run | 22.4% | 10.9% | 10.9, 10.5, 11.2 |

  By group, base against the mean of the three seeds: easy 79.5 to 85.9, medium 47.3 to 61.9, hard 50.4 to 64.4, extra 35.9 to 49.6; joins 37.2 to 50.2, GROUP BY 44.0 to 58.0, set operations 37.6 to 55.4, ORDER BY 52.5 to 69.9, nested 54.4 to 60.6 (n=169, the smallest gain).
- **Verdict:** H1 holds. Every seed beats the base by more than 5 points, and every paired interval is above zero (lowest bound +10.2).
- **Seeds against the grid:** on dev the three seeds span 65.3 to 68.0, wider than every difference in the grid (at most 1.3). The grid could not separate its configurations, and a single-seed grid is not enough to tune at this scale. The seed picked as best on dev (3407) is not the best on test, as expected when the pick is within noise.
- **Error analysis on test:** the rules agree with a hand reading of 40 failures on 25 of 40, fewer than on dev, because the rules often blame the join or the column when the real problem is the grouping or a missing condition. In the 40, 30 are clear errors: half are schema linking, 6 are conditions (3 of them a stored value written differently, like 'Stanford' for 'Stanford University'), 4 are grouping and 3 are DISTINCT. 10 are not clear errors: 3 column order, 5 problems in the gold (one sorts descending when the question asks ascending, one returns no rows, one sums every box and then keeps one row), and 2 defensible readings.
- **A new error the training introduced:** I split the 'no such column/table' errors by kind (scripts/unknown_names.py). On test, a real name used with the wrong table or alias falls from 435 (base) to 141 to 164 (seeds), which is most of the gain. But a real name **misspelled** rises from 12 to 36 to 50. Most of it is one table: in pilot_1 the model writes `pilot_skills` for `PilotSkills` in 25 to 38 of 82 questions, where the base did it once; and `detentions` for `Detention`. Spider train names are mostly snake_case, so the fine-tuned model learned that habit and applies it to names it should copy.
- **Next ideas (each a new pre-registered comparison):** example values per column in the prompt (stored values in the wrong form), training copies with renamed schemas in mixed case (the naming habit), and a check that rejects a query with names absent from the schema and asks again.

## 2026-12-11 · Export to Ollama, and what quantization costs

- **Asked:** does the fine-tuned model keep its accuracy when it is merged, converted to GGUF and served by Ollama at lower precision?
- **Tried:**
  - merged the adapter of the final configuration (seed 3407) into the 16-bit base (scripts/export_merged.py);
  - imported it into Ollama at f16, q8_0 and q4_K_M (scripts/Modelfile);
  - generated on dev with the same prompt and greedy decoding (src/generate_ollama.py);
  - compared each against the PyTorch run of the same adapter, paired by question.
- **Came out:** the first import crashed Ollama's runner. The cause was rope_theta read as 0 (DEBUGGING.md, item 5). After the fix:

  | Ollama model | Size | Dev EX | Against PyTorch (paired 95% CI) | Any column order | SQL that fails to run |
  |---|---|---|---|---|---|
  | f16 | 3.1 GB | 67.8% | -0.2 (-2.4, +1.9) | -0.4 (-2.5, +1.6) | |
  | q8_0 | 1.6 GB | 67.3% | -0.7 (-2.9, +1.5) | -1.0 (-3.1, +1.1) | |
  | q4_K_M | 1.0 GB | 66.0% | -2.0 (-4.3, +0.2) | **-2.4 (-4.6, -0.3)** | 14.4% (PyTorch 9.4%) |

- **Reading:**
  - The merge and the conversion cost nothing measurable.
  - q8_0 halves the size for free.
  - q4_K_M costs about 2 points, and under the official rule the interval excludes zero. Almost all of the loss is extra SQL that fails to run, so at 4 bits the model copies schema names less reliably: the same weakness the error analysis found.
  - Generation times were measured while other jobs shared the machine, so they are not reported as a benchmark.
- **Decision:** serve q8_0.

## 2026-12-11 · A larger model for context

- **Asked:** how does the fine-tuned 1.5B model compare with a larger model from the same family, used zero-shot with the same prompt? The pre-registration lists such models as context, not as part of the hypothesis.
- **Tried:** qwen2.5-coder:7b in Ollama (4-bit, 4.7 GB), greedy, on dev. The run was stopped once to free the machine and resumed where it stopped; I checked that all 1,034 lines align with dev.json. qwen3.5:9b was not run, to keep the laptop's load reasonable.
- **Came out:**
  - The 7B model scores 77.0% (74.4 to 79.6); 80.2% under the official rule.
  - That is +22.1 over the 1.5B base model and +9.0 (6.3 to 11.7) over the fine-tuned 1.5B model.
  - Only 3.8% of its SQL fails to run.
- **Reading:** fine-tuning closed 59% of the gap between the small and the large model ((68.0 - 54.8) / (77.0 - 54.8)), with a model a third of the size at 8 bits (1.6 GB against 4.7 GB). The larger model still wins on accuracy. Fine-tuning the 7B model would be the next comparison; it does not fit in 8 GB for training with this setup.
- **Not done:** the reference model on test. Dev is enough for context, and no choice depends on it.
