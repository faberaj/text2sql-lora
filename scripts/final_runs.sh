#!/usr/bin/env bash
# Final protocol, fixed on 2026-12-11 after the dev grid and before any test run.
# Configuration: LoRA r=32 (alpha 32), lr 2e-4, 1 epoch. Seed 3407 is the grid run; seeds 1 and 2 are new.
# 1) train the two new seeds and score them on dev (for the seed spread only, no choice is made from it);
# 2) generate on test once: base model and the three seeds;
# 3) score test once, each seed against the base.
set -euo pipefail
cd "$(dirname "$0")/.."
CFG="--r 32 --lr 2e-4 --epochs 1"
for s in 1 2; do
  R=r32_lr2e-4_e1_s$s
  python src/train.py --run $R $CFG --seed $s > runs_$R.log 2>&1
  python src/generate.py --split dev --adapter runs/$R/adapter --out outputs/${R}_dev.jsonl >> runs_$R.log 2>&1
  python src/evaluate.py --split dev outputs/base_dev.jsonl outputs/${R}_dev.jsonl > outputs/${R}_dev.eval.txt
  echo "DEV $R done" >> runs_final.log
done
python src/generate.py --split test --out outputs/base_test.jsonl > runs_test_base.log 2>&1
echo "TEST base generated" >> runs_final.log
for R in r32_lr2e-4_e1 r32_lr2e-4_e1_s1 r32_lr2e-4_e1_s2; do
  python src/generate.py --split test --adapter runs/$R/adapter --out outputs/${R}_test.jsonl > runs_test_$R.log 2>&1
  python src/evaluate.py --split test outputs/base_test.jsonl outputs/${R}_test.jsonl > outputs/${R}_test.eval.txt
  echo "TEST $R scored" >> runs_final.log
done
echo "ALL DONE" >> runs_final.log
