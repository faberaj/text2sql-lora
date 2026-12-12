# LoRA fine-tuning of a small model for text-to-SQL

A pre-registered study: does LoRA fine-tuning of Qwen2.5-Coder-1.5B-Instruct on Spider's training set raise execution accuracy on databases the model never saw, and where does it still fail?

Everything runs on one 8 GB laptop GPU (RTX 4060): 4-bit base model, LoRA training in about 18 minutes per run.

## Result

On Spider **test** (2,147 questions, 40 unseen databases), evaluated once:

| | Base (zero-shot) | LoRA r=32, 3 seeds |
|---|---|---|
| Execution accuracy | 53.1% (95% CI 51.0 to 55.2) | **65.7%** (sd 0.6) |
| Paired gain | | **+12.6 points** (each seed's paired 95% CI above +10) |
| Execution accuracy, any column order (official test-suite rule) | 55.8% | 69.6% |
| SQL that fails to run | 22.4% | 10.9% |

The pre-registered hypothesis (a gain of at least 5 points, paired interval above zero) holds for every seed.

What the error analysis found:

- Most of the gain is schema linking: the base model often uses a real column with the wrong table alias (435 test errors); the fine-tuned model does so far less (141 to 164).
- Fine-tuning also added a new error: it rewrites some names into the snake_case style of the training data, for example `pilot_skills` for the table `PilotSkills`, and `detentions` for `Detention`.
- About a quarter of the remaining "failures" in a hand-read sample are not model errors: columns in another order, mistakes in the gold query, or ambiguous questions.
- A one-seed grid over rank, learning rate and epochs was flat: its differences (at most 1.3 points) were smaller than the spread between seeds (2.7 points on dev).

![Training loss](figures/train_loss.png)

## Deployment with Ollama

The adapter was merged into the 16-bit base and imported into Ollama at three precisions. Each one was scored on dev against the PyTorch run of the same model, paired by question:

| Ollama model | Size | Dev execution accuracy | Against PyTorch (paired 95% CI) |
|---|---|---|---|
| f16 | 3.1 GB | 67.8% | -0.2 (-2.4 to +1.9) |
| q8_0 | 1.6 GB | 67.3% | -0.7 (-2.9 to +1.5) |
| q4_K_M | 1.0 GB | 66.0% | -2.0 (-4.3 to +0.2); -2.4 (-4.6 to -0.3) under the official rule |

- **q8_0 is free.** It halves the size and loses nothing measurable.
- **q4_K_M costs about 2 points,** almost all of it as extra SQL that fails to run (9.4% becomes 14.4%).
- **For context, a larger model of the same family wins.** Qwen2.5-Coder-7B, used zero-shot (4-bit, 4.7 GB), scores 77.0% on dev, 9.0 points above the fine-tuned 1.5B model (paired CI 6.3 to 11.7). Fine-tuning closed 59% of the gap between the small and the large model, with a model about a third of the size.
- **The first import crashed Ollama.** The cause and the fix are in [DEBUGGING.md](DEBUGGING.md), along with four other real problems from this project.

Full record: [PREREGISTRATION.md](PREREGISTRATION.md) (written before any model ran) and [RESEARCH_LOG.md](RESEARCH_LOG.md) (every step, with what was decided and why).

## Method

- **Data:** Spider 1.0 (CC BY-SA 4.0), official distribution, checked by SHA-256. Train 7,000 questions; dev 1,034 for every choice; test held out until the configuration was fixed in a commit.
- **Prompt:** the schema as `CREATE TABLE` statements, then the question; the answer is one SQLite query.
- **Training:** Unsloth + TRL SFT, LoRA on attention and MLP projections (r=32, alpha 32, lr 2e-4, 1 epoch, effective batch 16), loss only on the SQL tokens, no sequence packing.
- **Metric:** execution accuracy on read-only SQLite with a 10 s timeout; rows compared as multisets, in order only when the gold query has ORDER BY. 95% bootstrap intervals (10,000 resamples), paired bootstrap for differences.
- **Error analysis:** rule-based categories over the sqlglot parse (src/errors.py), checked against 40 failures read by hand on dev and on test.

## Reproduce

```bash
conda activate rsi                     # Python 3.11, torch with CUDA, unsloth, trl, peft, sqlglot
# put Spider in data/spider_data (see PREREGISTRATION.md for the source and hash)
python src/generate.py --split dev --out outputs/base_dev.jsonl
python src/train.py --run r32_lr2e-4_e1 --r 32 --lr 2e-4 --epochs 1
python src/generate.py --split dev --adapter runs/r32_lr2e-4_e1/adapter --out outputs/r32_lr2e-4_e1_dev.jsonl
python src/evaluate.py --split dev outputs/base_dev.jsonl outputs/r32_lr2e-4_e1_dev.jsonl
./scripts/final_runs.sh                # the two extra seeds and the single test run
python src/errors.py --split test outputs/r32_lr2e-4_e1_test.jsonl
```

## Layout

- `src/` — data access and safe execution (`spider_db.py`), prompt (`prompting.py`), generation, training, evaluation, error categories, SQL components and hardness (`sqlmeta.py`).
- `scripts/` — the final protocol, the seed summary and the name-error analysis.
- `results/` — every evaluation report, training metadata and the hand-read samples.

## Limits

- One base model and one dataset; Spider's gold queries contain errors, which caps any score.
- The hardness levels are a reimplementation and differ slightly from the official script.
- The primary metric is stricter than the official one about column order; both are reported.
- The larger local models that the pre-registration lists for context (served with Ollama) have not been run yet.

## Data and credits

Spider 1.0 (Yu et al., 2018, "Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task"), CC BY-SA 4.0. The dataset is not included here. The hand-read samples in `results/` quote Spider questions and SQL queries under the same license.
