"""Sorts wrong predictions into the pre-registered error categories.

Each failure gets the first category that applies, in this order:
  invalid SQL (subtypes: unknown column, unknown table, syntax, other runtime error)
  column order only      the same result with the columns in another order (right under the official rule)
  duplicate rows         the same set of rows, with more or fewer copies (DISTINCT)
  wrong join path       the set of tables differs and at least one of the two queries joins
  wrong table or column  the tables or the referenced columns differ
  wrong aggregation or grouping  aggregate functions, GROUP BY columns or HAVING differ
  wrong condition value  the literals in WHERE/HAVING differ
  wrong ordering or limit  ORDER BY columns, direction or LIMIT differ
  other                  same tables, columns, aggregates, literals and ordering, still a different result
The rules are a first pass; a fixed random sample is also written out to be read by hand.

Usage:
  python src/errors.py --split dev outputs/run_dev.jsonl [--sample 40 --sample_out results/x.md]
"""
import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

import sqlglot
from sqlglot import exp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spider_db import _norm, run, same_result, same_result_any_column_order  # noqa: E402

ORDER = ["invalid SQL", "column order only", "duplicate rows", "wrong join path", "wrong table or column", "wrong aggregation or grouping",
         "wrong condition value", "wrong ordering or limit", "other"]


def _parse(sql):
    try:
        return sqlglot.parse_one(sql, read="sqlite")
    except Exception:
        return None


def _tables(t):
    return {x.name.lower() for x in t.find_all(exp.Table)}


def _is_dq_string(c) -> bool:
    """SQLite reads an unqualified "double-quoted" name as a string when no column has that name;
    Spider uses it for strings ("CV"), and sqlglot parses it as a column."""
    return isinstance(c.this, exp.Identifier) and c.this.quoted and not c.table


def _columns(t):
    return {c.name.lower() for c in t.find_all(exp.Column) if c.name and not _is_dq_string(c)}


def _aggs(t):
    return Counter(f"{type(a).__name__}({','.join(sorted(_columns(a))) or '*'})".lower()
                   for a in t.find_all(exp.AggFunc))


def _group(t):
    return Counter(",".join(sorted(_columns(g))) for g in t.find_all(exp.Group)), t.find(exp.Having) is not None


def _literals(t):
    out = Counter()
    for clause in list(t.find_all(exp.Where)) + list(t.find_all(exp.Having)):
        for lit in clause.find_all(exp.Literal):
            out[lit.this.strip() if lit.is_string else lit.this] += 1  # case kept: SQLite = is case-sensitive
        for c in clause.find_all(exp.Column):
            if _is_dq_string(c):
                out[c.name.strip()] += 1
    return out


def _ordering(t):
    keys = []
    for o in t.find_all(exp.Order):
        for e in o.expressions:
            keys.append((e.this.sql().lower(), bool(e.args.get("desc"))))
    lim = [lim.expression.sql() if lim.expression else lim.sql() for lim in t.find_all(exp.Limit)]
    return keys, lim


def _invalid_subtype(err: str) -> str:
    e = err.lower()
    if "no such column" in e or "ambiguous column" in e:
        return "unknown or ambiguous column"
    if "no such table" in e:
        return "unknown table"
    if "syntax error" in e or "incomplete input" in e or "unrecognized token" in e or e == "empty":
        return "syntax"
    if "interrupted" in e:
        return "timeout"
    return "other runtime error"


def categorize(gold: str, pred: str, err: str | None) -> tuple[str, str]:
    if err:
        return "invalid SQL", _invalid_subtype(err)
    g, p = _parse(gold), _parse(pred)
    if g is None or p is None:
        return "other", "parser could not read one of the queries"
    gt, pt = _tables(g), _tables(p)
    joins = bool(g.find(exp.Join)) or bool(p.find(exp.Join)) or len(gt) > 1 or len(pt) > 1
    if gt != pt:
        detail = f"gold {sorted(gt)} pred {sorted(pt)}"
        return ("wrong join path" if joins else "wrong table or column"), detail
    if _columns(g) != _columns(p):
        return "wrong table or column", f"only gold {sorted(_columns(g) - _columns(p))} only pred {sorted(_columns(p) - _columns(g))}"
    if _aggs(g) != _aggs(p) or _group(g) != _group(p):
        return "wrong aggregation or grouping", ""
    if _literals(g) != _literals(p):
        return "wrong condition value", f"gold {dict(_literals(g))} pred {dict(_literals(p))}"
    if _ordering(g) != _ordering(p):
        return "wrong ordering or limit", ""
    return "other", ""


def analyze(path: Path, split: str) -> list[dict]:
    out = []
    for i, line in enumerate(path.open()):
        x = json.loads(line)
        gold_rows, _ = run(x["db_id"], split, x["gold"])
        pred_rows, err = run(x["db_id"], split, x["pred"]) if x["pred"] else (None, "empty")
        ordered = "order by" in x["gold"].lower()
        if same_result(pred_rows, gold_rows, ordered):
            continue
        if err is None and same_result_any_column_order(pred_rows, gold_rows, ordered):
            cat, detail = "column order only", ""
        elif err is None and gold_rows is not None and \
                {tuple(map(_norm, r)) for r in pred_rows} == {tuple(map(_norm, r)) for r in gold_rows}:
            cat, detail = "duplicate rows", f"gold {len(gold_rows)} rows, pred {len(pred_rows)}"
        else:
            cat, detail = categorize(x["gold"], x["pred"], err)
        if gold_rows == []:
            detail = (detail + "; " if detail else "") + "gold returns no rows"
        out.append({"i": i, "db_id": x["db_id"], "question": x["question"], "gold": x["gold"],
                    "pred": x["pred"], "error": err, "category": cat, "detail": detail})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("file")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--sample_out", default=None)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    fails = analyze(Path(args.file), args.split)
    n = sum(1 for _ in open(args.file))
    print(f"{Path(args.file).name}: {len(fails)} wrong of {n}")
    cats = Counter(f["category"] for f in fails)
    for c in ORDER:
        print(f"  {c:<32} {cats[c]:4d}  ({100 * cats[c] / len(fails):4.1f}% of failures)")
    inv = Counter(f["detail"].split(";")[0] for f in fails if f["category"] == "invalid SQL")
    for k, v in inv.most_common():
        print(f"      invalid: {k:<28} {v:4d}")
    empty = sum(1 for f in fails if "gold returns no rows" in f["detail"])
    print(f"  failures where the gold query returns no rows: {empty}")
    if args.sample and args.sample_out:
        rnd = random.Random(args.seed)
        pick = sorted(rnd.sample(fails, min(args.sample, len(fails))), key=lambda f: f["i"])
        lines = [f"# Hand-read sample: {len(pick)} failures of {Path(args.file).name} (seed {args.seed})", ""]
        for f in pick:
            lines += [f"## #{f['i']} · {f['db_id']} · rule: {f['category']}", "",
                      f"- Question: {f['question']}", f"- Gold: `{f['gold']}`", f"- Pred: `{f['pred']}`"]
            if f["error"]:
                lines.append(f"- Error: {f['error']}")
            if f["detail"]:
                lines.append(f"- Rule detail: {f['detail']}")
            lines += ["- Hand label: ", ""]
        Path(args.sample_out).write_text("\n".join(lines))


if __name__ == "__main__":
    main()
