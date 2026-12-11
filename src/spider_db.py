"""Spider databases: schema text for the prompt, and safe query execution with a timeout."""
import sqlite3
import time
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "spider_data"


def db_path(db_id: str, split: str) -> Path:
    folder = "test_database" if split == "test" else "database"
    return DATA / folder / db_id / f"{db_id}.sqlite"


def schema_text(db_id: str, split: str) -> str:
    """CREATE TABLE statements as stored in the database, one per table."""
    con = sqlite3.connect(f"file:{db_path(db_id, split)}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL "
            "AND name NOT LIKE 'sqlite_%' ORDER BY rowid"
        ).fetchall()
    finally:
        con.close()
    return "\n\n".join(" ".join(r[0].split()) + ";" for r in rows)


def run(db_id: str, split: str, sql: str, timeout_s: float = 10.0):
    """Returns (rows, error). rows is None when the query fails or times out."""
    con = sqlite3.connect(f"file:{db_path(db_id, split)}?mode=ro", uri=True)
    con.text_factory = lambda b: b.decode("utf-8", errors="replace")
    deadline = time.monotonic() + timeout_s
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
    try:
        return con.execute(sql).fetchall(), None
    except Exception as e:  # invalid SQL, runtime error or interrupted by the timeout
        return None, f"{type(e).__name__}: {e}"
    finally:
        con.close()


def _norm(v):
    if isinstance(v, float):
        return round(v, 6)
    return v


def same_result(pred_rows, gold_rows, ordered: bool) -> bool:
    """Spider-style execution match: multiset of rows, or sequence when the gold query orders."""
    if pred_rows is None or gold_rows is None:
        return False
    p = [tuple(_norm(v) for v in r) for r in pred_rows]
    g = [tuple(_norm(v) for v in r) for r in gold_rows]
    if ordered:
        return p == g
    return Counter(p) == Counter(g)


def same_result_any_column_order(pred_rows, gold_rows, ordered: bool) -> bool:
    """Secondary metric: like same_result, but the columns may come in any order, as in the
    official Spider test-suite evaluation (Zhong et al., 2020), which accepts a column permutation."""
    if same_result(pred_rows, gold_rows, ordered):
        return True
    if pred_rows is None or gold_rows is None or len(pred_rows) != len(gold_rows) or not gold_rows:
        return False
    p = [tuple(_norm(v) for v in r) for r in pred_rows]
    g = [tuple(_norm(v) for v in r) for r in gold_rows]
    k = len(g[0])
    if any(len(r) != k for r in p):
        return False
    gcols = [Counter(r[i] for r in g) for i in range(k)]
    pcols = [Counter(r[j] for r in p) for j in range(k)]
    options = [[j for j in range(k) if pcols[j] == gcols[i]] for i in range(k)]

    def perms(i, used):
        if i == k:
            yield []
            return
        for j in options[i]:
            if j not in used:
                for rest in perms(i + 1, used | {j}):
                    yield [j] + rest

    for perm in perms(0, frozenset()):
        q = [tuple(r[j] for j in perm) for r in p]
        if (q == g) if ordered else (Counter(q) == Counter(g)):
            return True
    return False
