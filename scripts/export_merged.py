"""Merges the LoRA adapter into the 16-bit base model and saves it as safetensors for `ollama create`.

The adapter was trained on the 4-bit base (QLoRA); merging into the 16-bit weights is the usual
route, and the dev score of the exported model measures what that costs.

Usage: python scripts/export_merged.py --adapter runs/r32_lr2e-4_e1/adapter --out export/merged
"""
import argparse

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen2.5-Coder-1.5B-Instruct")
ap.add_argument("--adapter", required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

tok = AutoTokenizer.from_pretrained(args.base)
model = AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.bfloat16, device_map="cuda")
model = PeftModel.from_pretrained(model, args.adapter).merge_and_unload()
model.save_pretrained(args.out, safe_serialization=True)
tok.save_pretrained(args.out)

# transformers 5 writes rope_theta inside rope_parameters; Ollama 0.22's converter reads the
# top-level key, and without it the GGUF gets rope.freq_base = 0 and the runner crashes on NaN logits.
import json  # noqa: E402
from pathlib import Path  # noqa: E402
cfg_path = Path(args.out) / "config.json"
cfg = json.loads(cfg_path.read_text())
if "rope_theta" not in cfg and "rope_parameters" in cfg:
    cfg["rope_theta"] = cfg["rope_parameters"]["rope_theta"]
    cfg_path.write_text(json.dumps(cfg, indent=2))
print("saved", args.out)
