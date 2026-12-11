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
