# Pre-registration: LoRA fine-tuning of a small model for text-to-SQL

Written on 2026-12-11, before running any model on this data. Any later change to this plan is logged in RESEARCH_LOG.md with its date and reason.

## Question

Can LoRA fine-tuning of a small open model on Spider's training set raise **execution accuracy** on databases the model never saw, and on which kinds of SQL does it help or fail?

## Data (Spider 1.0, CC BY-SA 4.0)

- Source: the official Yale distribution, `spider_data.zip`, SHA-256 `00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b`. The same hash is published by an independent re-host on Hugging Face.
- **Train:** `train_spider.json`, 7,000 questions over 140 databases.
- **Dev:** `dev.json`, 1,034 questions over 20 databases. It is used for prompt choice, hyperparameters and checkpoint selection.
- **Test:** `test.json`, 2,147 questions over 206 databases. It is held out: it is never used for training or for any choice, and it is evaluated once, at the end.
- Spider splits by database, so dev and test measure generalization to unseen schemas, not memorized tables.

## Models

- **Base:** Qwen2.5-Coder-1.5B-Instruct, loaded in 4 bits with Unsloth. It fits in the 8 GB RTX 4060 for both training and inference.
- **Fine-tuned:** the same model with LoRA adapters, trained on Spider train.
- **Context only:** larger local models served with Ollama, with the same prompt. They are reported for reference, not as the hypothesis.

## Prompt

The database schema as `CREATE TABLE` statements, then the question, then an instruction to answer with a single SQLite query. The prompt is fixed on dev before the test run, and it is the same for every model.

## Metric

- **Execution accuracy (EX):** a prediction is correct when its result on the SQLite database equals the gold query's result. Rows are compared as multisets; row order counts only when the gold query has ORDER BY. Each query gets a 10-second timeout. Invalid SQL, errors and timeouts count as wrong.
- **Breakdowns:** Spider hardness (easy, medium, hard, extra) and SQL components present in the gold query (JOIN, GROUP BY, nested query, set operation, ORDER BY with LIMIT).
- **Uncertainty:** 95% bootstrap confidence intervals over questions (10,000 resamples) for each EX, and a paired bootstrap for the difference between fine-tuned and base.

## Hypothesis and criterion

- **H1:** the LoRA model beats the zero-shot base model on test EX by at least 5 points, with the paired 95% interval of the difference above zero.
- The result is reported whatever it is, including no gain or a loss, with the per-category breakdown.

## Training plan

- LoRA on the attention and MLP projections. Rank, learning rate and number of epochs are chosen on dev with a small grid, and every run is logged in TensorBoard.
- The final configuration is trained with three seeds, and the test result is reported as their mean and spread.
- The loss is computed only on the SQL answer tokens, not on the prompt.

## Error analysis

On dev during development and on test at the end: a sample of failures read by hand and classified as wrong column or table, wrong join path, wrong aggregation or grouping, wrong condition value, wrong ordering or limit, or invalid SQL.
