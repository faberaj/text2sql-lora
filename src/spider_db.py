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
