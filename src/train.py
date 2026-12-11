"""LoRA fine-tuning on Spider train with Unsloth + TRL. Loss only on the SQL answer.

Usage:
  python src/train.py --run r16_lr2e-4_e1 --r 16 --lr 2e-4 --epochs 1 --seed 3407
Logs go to runs/<run>/ (TensorBoard) and the adapter to runs/<run>/adapter.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prompting import messages  # noqa: E402

BASE = "unsloth/Qwen2.5-Coder-1.5B-Instruct-bnb-4bit"
ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--r", type=int, default=16)
    ap.add_argument("--alpha", type=int, default=None)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--epochs", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=3407)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--max_len", type=int, default=2048)
    args = ap.parse_args()

    from unsloth import FastLanguageModel
    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    model, tok = FastLanguageModel.from_pretrained(BASE, max_seq_length=args.max_len, load_in_4bit=True)
    model = FastLanguageModel.get_peft_model(
        model, r=args.r, lora_alpha=args.alpha or args.r, lora_dropout=0.0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth", random_state=args.seed,
    )

    train = json.load(open(ROOT / "data" / "spider_data" / "train_spider.json"))
    rows = [{"prompt": messages(x["question"], x["db_id"], "train"),
             "completion": [{"role": "assistant", "content": " ".join(x["query"].split())}]}
            for x in train]
    ds = Dataset.from_list(rows).shuffle(seed=args.seed)

    out = ROOT / "runs" / args.run
    cfg = SFTConfig(
        output_dir=str(out), per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=args.accum, num_train_epochs=args.epochs,
        learning_rate=args.lr, lr_scheduler_type="cosine", warmup_ratio=0.03,
        logging_steps=10, save_strategy="no", report_to="tensorboard",
        logging_dir=str(out / "tb"), seed=args.seed, max_length=args.max_len,
        completion_only_loss=True, packing=False, group_by_length=True, bf16=True, optim="adamw_8bit",
    )
    trainer = SFTTrainer(model=model, processing_class=tok, train_dataset=ds, args=cfg)
    stats = trainer.train()
    model.save_pretrained(str(out / "adapter"))
    tok.save_pretrained(str(out / "adapter"))
    (out / "train_meta.json").write_text(json.dumps(
        {**vars(args), "base": BASE, "n_train": len(ds), "train_runtime_s": stats.metrics.get("train_runtime"),
         "train_loss": stats.metrics.get("train_loss")}, indent=2))


if __name__ == "__main__":
    main()
