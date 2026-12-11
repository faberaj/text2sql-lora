"""The single prompt used for every model (fixed on dev before the test run)."""
import re

from spider_db import schema_text

SYSTEM = (
    "You are an expert SQL analyst. Given a SQLite database schema and a question, "
    "answer with one SQLite query that returns exactly what the question asks. "
    "Reply with the SQL only, no explanation."
)


def messages(question: str, db_id: str, split: str) -> list[dict]:
    user = f"Database schema:\n{schema_text(db_id, split)}\n\nQuestion: {question}\n\nSQL:"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def extract_sql(text: str) -> str:
    """Takes the first SQL statement from a reply, with or without a ```sql fence."""
    m = re.search(r"```(?:sql|sqlite)?\s*(.*?)```", text, flags=re.S | re.I)
    sql = m.group(1) if m else text
    sql = sql.strip()
    sql = sql.split(";")[0].strip()
    return " ".join(sql.split())
