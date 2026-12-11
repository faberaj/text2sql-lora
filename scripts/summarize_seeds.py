"""Mean and spread over seeds, read from the evaluate.py reports.

Usage: python scripts/summarize_seeds.py dev|test run1 run2 run3
"""
import re
import statistics as st
import sys
from pathlib import Path

split, runs = sys.argv[1], sys.argv[2:]
pat = {
    "EX": r"_%s\.jsonl: EX ([\d.]+)%%",
    "EX any column order": r"_%s\.jsonl: EX [\d.]+%%.*\n  EX with any column order[^:]*: ([\d.]+)%%",
    "gain over base": r"Difference \(second minus first\): ([+-][\d.]+) points",
    "gain, any column order": r"Difference with any column order: ([+-][\d.]+) points",
}
rows = {k: [] for k in pat}
for r in runs:
    text = Path(f"outputs/{r}_{split}.eval.txt").read_text()
    for k, p in pat.items():
        rx = p % split if "%s" in p else p
        m = re.search(r.replace(".", r"\.") + rx if k.startswith("EX") else rx, text)
        rows[k].append(float(m.group(1)) if m else float("nan"))
base = re.search(r"base_%s\.jsonl: EX ([\d.]+)%%" % split, text)
print(f"{split}: base EX {base.group(1)}%, {len(runs)} seeds")
for k, v in rows.items():
    sd = st.stdev(v) if len(v) > 1 else 0.0
    print(f"  {k:<24} " + "  ".join(f"{x:5.1f}" for x in v) + f"   mean {st.mean(v):5.1f}  sd {sd:.1f}  range {min(v):.1f} to {max(v):.1f}")
