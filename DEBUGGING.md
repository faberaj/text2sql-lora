# Debugging log

Five problems that came up in this project, each with the symptom, the hypothesis, the test that settled it and the fix. All are real and happened in the order shown. Three of them would have produced a wrong number without failing loudly.

## 1. The dataset download was a web page

- **Symptom:** the Spider archive from the Google Drive id that the Hugging Face loading script still points to (`1_AckYkin...`) was not a zip file.
- **Hypothesis:** the link is dead and Drive returns an HTML error page with status 200.
- **Test:** `file` on the download said HTML, and its content was a "not found" page.
- **Fix:** the official Yale distribution (id `1403EGqz...`). Its SHA-256 matches the one published by an independent re-host, and it is recorded in PREREGISTRATION.md.
- **Lesson:** check a download by its hash, not by the absence of an error.

## 2. Every training example was "2 tokens long"

- **Symptom:** a check of prompt lengths before training reported a length of 2 for all 7,000 examples.
- **Hypothesis:** `len()` was measuring a container, not the tokens.
- **Test:** in transformers 5, `apply_chat_template(..., tokenize=True)` returns a `BatchEncoding` (a dict with `input_ids` and `attention_mask`), so `len()` returns 2.
- **Fix:** render the template to text, then tokenize it. Real lengths: median 366 tokens, p99 1,814, none over the 2,048 limit, so nothing is truncated.
- **Lesson:** a sanity check needs its own sanity check. A constant is never a plausible distribution of lengths.

## 3. The trainer saw 1,728 examples instead of 7,000

- **Symptom:** a 9-step smoke run reported 1,728 rows in the training set.
- **Hypothesis:** sequence packing was on, so several examples were concatenated into each 2,048-token row.
- **Test:** the processed dataset had packed rows. Unsloth turns packing on by default, even though the TRL default is off.
- **Why it matters:** packing is safe only if attention cannot cross example boundaries. That needs FlashAttention 2 or xFormers with position resets, and neither was available here. Without that guarantee each SQL answer could attend to other examples' schemas.
- **Fix:** `packing=False` and `group_by_length=True`, which keeps padding low. A separate check on one collated batch confirmed that the loss covers only the SQL: 13 of 233 tokens carry loss.
- **Lesson:** read the effective configuration, not the one you wrote. Library defaults change between wrappers.

## 4. The metric marked correct answers as wrong

- **Symptom:** reading dev failures by hand turned up predictions with the right rows and the columns in another order, for example `SELECT Region, Population` against `SELECT Population, Region`.
- **Hypothesis:** the comparison was stricter than the official one.
- **Test:** the official Spider test-suite evaluation (Zhong et al., 2020) accepts a column permutation, and mine compared tuples position by position.
- **Fix:** I kept the pre-registered metric as the primary one, unchanged, and added the official rule as a secondary metric (`same_result_any_column_order`). I added it before the test run and committed it with the reason. On test the gap between them is about 4 points for the fine-tuned model, and the gain over the base holds under both.
- **Lesson:** read the failures before trusting the score. Changing the primary metric after seeing results would open the door to choosing the metric by its result, so the fix adds a metric instead of replacing one.

## 5. The exported model crashed Ollama

- **Symptom:** after merging the adapter and importing it with `ollama create`, every request failed with "model runner has unexpectedly stopped". This happened at f16, q8_0 and q4_K_M alike.
- **Hypothesis 1, a bad merge:** ruled out. The merged weights had no NaN (max absolute value 354, within f16 range), and the merged model generated the same SQL as the adapter run in PyTorch.
- **Hypothesis 2, the conversion:** the server log showed `Assertion 'found' failed` in `llama_sampler_dist_apply`, which happens when the logits are NaN. The model metadata printed at load time showed `qwen2.rope.freq_base = 0.000000`.
- **Cause:** transformers 5 saves `rope_theta` inside a `rope_parameters` block in `config.json`. Ollama 0.22's converter reads the top-level `rope_theta`, found nothing and wrote 0. A RoPE base of 0 turns the positional rotation into NaN.
- **Fix:** write `rope_theta` back at the top level before `ollama create` (scripts/export_merged.py does it). After that, all three precisions answer correctly.
- **Lesson:** when a format changes between library versions, the failure shows up far downstream. The metadata dump at load time was the shortest path to the cause.
