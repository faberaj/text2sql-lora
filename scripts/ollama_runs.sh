#!/usr/bin/env bash
# Ollama runs, after the test result of the study (2026-12-11). None of them feeds a choice.
# 1) the fine-tuned model exported to Ollama at three precisions, on dev: what the export and
#    the quantization cost against the PyTorch run (outputs/r32_lr2e-4_e1_dev.jsonl);
# 2) the larger zero-shot reference models named in the pre-registration, on dev and test.
set -euo pipefail
cd "$(dirname "$0")/.."
for q in ${FT_QUANTS-f16 q8_0 q4_K_M}; do
  R=ollama_ft_${q}
  python src/generate_ollama.py --split dev --model text2sql-qwen1.5b:$q --out outputs/${R}_dev.jsonl > runs_$R.log 2>&1
  python src/evaluate.py --split dev outputs/r32_lr2e-4_e1_dev.jsonl outputs/${R}_dev.jsonl > outputs/${R}_dev.eval.txt
  ollama stop text2sql-qwen1.5b:$q || true
  echo "$R done" >> runs_ollama.log
done
for spec in "qwen2.5-coder:7b coder7b" "qwen3.5:9b qwen35_9b --no_think"; do
  set -- $spec
  M=$1; R=ollama_$2; shift 2
  for split in dev test; do
    python src/generate_ollama.py --split $split --model $M "$@" --resume --out outputs/${R}_${split}.jsonl >> runs_${R}_${split}.log 2>&1
    python src/evaluate.py --split $split outputs/base_${split}.jsonl outputs/${R}_${split}.jsonl > outputs/${R}_${split}.eval.txt
    echo "$R $split done" >> runs_ollama.log
  done
  ollama stop $M || true
done
echo "ALL DONE" >> runs_ollama.log
