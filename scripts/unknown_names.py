"""Splits 'no such table/column' errors into three kinds:
a real name used with the wrong table or alias, a real name misspelled (case, underscore or plural),
and a name that does not exist in the schema in any form.

Usage: python scripts/unknown_names.py   (reads the dev and test outputs of the final runs)
"""
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from errors import analyze  # noqa: E402
from spider_db import db_path  # noqa: E402

cache = {}


def schema_names(db, split):
    if (db, split) not in cache:
        con = sqlite3.connect(f"file:{db_path(db, split)}?mode=ro", uri=True)
        s = set()
        for (t,) in con.execute("select name from sqlite_master where type='table'"):
            s.add(t)
            for c in con.execute(f'pragma table_info("{t}")'):
                s.add(c[1])
        con.close()
        cache[(db, split)] = s
    return cache[(db, split)]


def key(n):
    k = n.lower().replace("_", "")
    return k[:-1] if k.endswith("s") else k


RUNS = [("dev", ["base_dev", "r32_lr2e-4_e1_dev"]),
        ("test", ["base_test", "r32_lr2e-4_e1_test", "r32_lr2e-4_e1_s1_test", "r32_lr2e-4_e1_s2_test"])]
for split, files in RUNS:
    for f in files:
        c = Counter()
        for x in analyze(Path(f"outputs/{f}.jsonl"), split):
            m = re.search(r"no such (table|column): (\S+)", x["error"] or "")
            if not m:
                continue
            n = m.group(2).split(".")[-1]
            names = schema_names(x["db_id"], split)
            if n.lower() in {s.lower() for s in names}:
                c["real name, wrong table or alias"] += 1
            elif key(n) in {key(s) for s in names}:
                c["misspelled real name (underscore or plural)"] += 1
            else:
                c["invented name"] += 1
        print(f"{f:<24}", dict(sorted(c.items())))
