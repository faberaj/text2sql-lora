"""Generates SQL for a Spider split with a Hugging Face model (optionally with a LoRA adapter).

Usage:
  python src/generate.py --split dev --out outputs/base_dev.jsonl
  python src/generate.py --split dev --adapter runs/<run>/adapter --out outputs/lora_dev.jsonl
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompting import extract_sql, messages  # noqa: E402

BASE = "unsloth/Qwen2.5-Coder-1.5B-Instruct-bnb-4bit"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=BASE)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max_new_tokens", type=int, default=256)
    args = ap.parse_args()

    from unsloth import FastLanguageModel
    import torch

    model, tok = FastLanguageModel.from_pretrained(args.model, max_seq_length=4096, load_in_4bit=True)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    FastLanguageModel.for_inference(model)
    tok.padding_side = "left"

    data_dir = Path(__file__).resolve().parent.parent / "data" / "spider_data"
    items = json.load(open(data_dir / f"{args.split}.json"))
    if args.limit:
        items = items[: args.limit]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    with out.open("w") as f:
        for i in range(0, len(items), args.batch):
            chunk = items[i : i + args.batch]
            texts = [
                tok.apply_chat_template(messages(x["question"], x["db_id"], args.split),
                                        tokenize=False, add_generation_prompt=True)
                for x in chunk
            ]
            enc = tok(texts, return_tensors="pt", padding=True).to("cuda")
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=args.max_new_tokens, do_sample=False,
                                     pad_token_id=tok.pad_token_id or tok.eos_token_id)
            replies = tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            for x, r in zip(chunk, replies):
                f.write(json.dumps({"db_id": x["db_id"], "question": x["question"], "gold": x["query"],
                                    "raw": r, "pred": extract_sql(r)}) + "\n")
            done = min(i + args.batch, len(items))
            print(f"{done}/{len(items)} {time.time() - t0:.0f}s", flush=True)
    meta = {"model": args.model, "adapter": args.adapter, "split": args.split, "n": len(items),
            "seconds": round(time.time() - t0, 1), "max_new_tokens": args.max_new_tokens, "greedy": True}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
