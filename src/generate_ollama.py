"""Generates SQL for a Spider split with a model served by a local Ollama, using the same prompt.

Used for the reference models (larger, zero-shot) and for checking the fine-tuned model after
its export to Ollama. Greedy decoding (temperature 0), thinking off for models that have it.

Usage:
  python src/generate_ollama.py --split dev --model qwen2.5-coder:7b --out outputs/ollama_coder7b_dev.jsonl
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompting import extract_sql, messages  # noqa: E402

URL = "http://localhost:11434/api/chat"


def chat(model: str, msgs: list[dict], max_new_tokens: int, think: bool | None) -> tuple[str, dict]:
    body = {"model": model, "messages": msgs, "stream": False, "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 0, "num_ctx": 4096, "num_predict": max_new_tokens}}
    if think is not None:
        body["think"] = think
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        out = json.loads(r.read())
    return out["message"]["content"], {k: out.get(k) for k in ("prompt_eval_count", "eval_count", "total_duration")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max_new_tokens", type=int, default=256)
    ap.add_argument("--no_think", action="store_true", help="send think=false (models with a thinking mode)")
    ap.add_argument("--resume", action="store_true", help="keep the lines already in --out and continue after them")
    args = ap.parse_args()

    data_dir = Path(__file__).resolve().parent.parent / "data" / "spider_data"
    items = json.load(open(data_dir / f"{args.split}.json"))
    if args.limit:
        items = items[: args.limit]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    think = False if args.no_think else None

    t0 = time.time()
    truncated_prompt = 0
    done = sum(1 for _ in out.open()) if (args.resume and out.exists()) else 0
    with out.open("a" if done else "w") as f:
        for i, x in enumerate(items):
            if i < done:
                continue
            msgs = messages(x["question"], x["db_id"], args.split)
            reply, stats = chat(args.model, msgs, args.max_new_tokens, think)
            if (stats.get("prompt_eval_count") or 0) >= 4096 - args.max_new_tokens:
                truncated_prompt += 1
            f.write(json.dumps({"db_id": x["db_id"], "question": x["question"], "gold": x["query"],
                                "raw": reply, "pred": extract_sql(reply)}) + "\n")
            if (i + 1) % 50 == 0 or i + 1 == len(items):
                print(f"{i + 1}/{len(items)} {time.time() - t0:.0f}s", flush=True)
    meta = {"model": f"ollama:{args.model}", "split": args.split, "n": len(items), "think": think,
            "seconds": round(time.time() - t0, 1), "max_new_tokens": args.max_new_tokens, "greedy": True,
            "prompts_near_context_limit": truncated_prompt}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
