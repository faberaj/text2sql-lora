"""Execution accuracy with breakdowns and bootstrap intervals.

Usage:
  python src/evaluate.py --split dev outputs/base_dev.jsonl [outputs/lora_dev.jsonl]
With two files, it also reports the paired bootstrap of the difference (second minus first).
"""
import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spider_db import run, same_result, same_result_any_column_order  # noqa: E402
from sqlmeta import components, hardness  # noqa: E402

COMPONENTS = ["join", "group_by", "nested", "set_op", "order_by"]


def score(path: Path, split: str) -> list[dict]:
    rows = []
    for line in path.open():
        x = json.loads(line)
        gold_rows, gerr = run(x["db_id"], split, x["gold"])
        pred_rows, perr = run(x["db_id"], split, x["pred"]) if x["pred"] else (None, "empty")
        ordered = "order by" in x["gold"].lower()
        c = components(x["gold"])
        rows.append({
            "ok": bool(gerr is None and same_result(pred_rows, gold_rows, ordered)),
            "ok_any_order": bool(gerr is None and same_result_any_column_order(pred_rows, gold_rows, ordered)),
            "error": perr,
            "hardness": hardness(x["gold"]),
            **{k: bool(c.get(k)) for k in COMPONENTS},
        })
    return rows


def boot_ci(values, n=10_000, seed=0):
    rnd = random.Random(seed)
    k = len(values)
    means = sorted(sum(values[rnd.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


def report(name, rows):
    ok = [r["ok"] for r in rows]
    lo, hi = boot_ci(ok)
    print(f"\n{name}: EX {100 * sum(ok) / len(ok):.1f}%  (95% CI {100 * lo:.1f} to {100 * hi:.1f}), n={len(ok)}")
    ok2 = [r["ok_any_order"] for r in rows]
    lo2, hi2 = boot_ci(ok2)
    print(f"  EX with any column order (official test-suite rule): {100 * sum(ok2) / len(ok2):.1f}%  "
          f"(95% CI {100 * lo2:.1f} to {100 * hi2:.1f})")
    invalid = sum(1 for r in rows if r["error"])
    print(f"  SQL that failed to run: {invalid} ({100 * invalid / len(rows):.1f}%)")
    groups = defaultdict(list)
    for r in rows:
        groups["hardness=" + r["hardness"]].append(r["ok"])
        for k in COMPONENTS:
            if r[k]:
                groups[k].append(r["ok"])
    for g in sorted(groups):
        v = groups[g]
        print(f"  {g:<18} {100 * sum(v) / len(v):5.1f}%  n={len(v)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    scored = [score(Path(f), args.split) for f in args.files]
    for f, rows in zip(args.files, scored):
        report(Path(f).name, rows)
    if len(scored) == 2:
        a, b = scored
        assert len(a) == len(b), "paired comparison needs the same questions"
        diff = [int(y["ok"]) - int(x["ok"]) for x, y in zip(a, b)]
        lo, hi = boot_ci(diff)
        print(f"\nDifference (second minus first): {100 * sum(diff) / len(diff):+.1f} points "
              f"(paired 95% CI {100 * lo:+.1f} to {100 * hi:+.1f})")
        diff2 = [int(y["ok_any_order"]) - int(x["ok_any_order"]) for x, y in zip(a, b)]
        lo2, hi2 = boot_ci(diff2)
        print(f"Difference with any column order: {100 * sum(diff2) / len(diff2):+.1f} points "
              f"(paired 95% CI {100 * lo2:+.1f} to {100 * hi2:+.1f})")


if __name__ == "__main__":
    main()
