"""SQL components and a Spider-style hardness level, read from the gold query with sqlglot.

The hardness rules follow the Spider paper's definition (counts of clause components, set
operations, nested queries and extra aggregations/columns/conditions). They are reimplemented
here on top of sqlglot, so they can differ from the official script on a few edge cases.
"""
import sqlglot
from sqlglot import exp


def components(sql: str) -> dict:
    try:
        tree = sqlglot.parse_one(sql, read="sqlite")
    except Exception:
        return {"parse_error": True}
    selects = list(tree.find_all(exp.Select))
    top = tree if isinstance(tree, exp.Select) else (selects[0] if selects else tree)
    where = top.args.get("where")
    n_conds = 0
    if where is not None:
        n_conds = 1 + len(list(where.find_all(exp.And))) + len(list(where.find_all(exp.Or)))
    return {
        "parse_error": False,
        "join": len(list(tree.find_all(exp.Join))) > 0,
        "n_joins": len(list(tree.find_all(exp.Join))),
        "group_by": tree.find(exp.Group) is not None,
        "having": tree.find(exp.Having) is not None,
        "order_by": tree.find(exp.Order) is not None,
        "limit": tree.find(exp.Limit) is not None,
        "nested": len(selects) > 1 and not isinstance(tree, (exp.Union, exp.Intersect, exp.Except)),
        "set_op": isinstance(tree, (exp.Union, exp.Intersect, exp.Except))
        or tree.find(exp.Union, exp.Intersect, exp.Except) is not None,
        "like": tree.find(exp.Like) is not None,
        "or": where is not None and where.find(exp.Or) is not None,
        "n_aggs": len(list(top.find_all(exp.AggFunc))) if top is not None else 0,
        "n_select_cols": len(top.expressions) if isinstance(top, exp.Select) else 0,
        "n_where_conds": n_conds,
        "n_group_cols": len(top.args["group"].expressions) if isinstance(top, exp.Select) and top.args.get("group") else 0,
    }


def hardness(sql: str) -> str:
    c = components(sql)
    if c.get("parse_error"):
        return "unknown"
    comp1 = sum([
        c["n_where_conds"] > 0, c["group_by"], c["order_by"], c["limit"],
        c["n_joins"] > 0, c["or"], c["like"],
    ])
    comp2 = sum([c["set_op"], c["nested"]])
    others = sum([
        c["n_aggs"] > 1, c["n_select_cols"] > 1, c["n_where_conds"] > 1, c["n_group_cols"] > 1,
    ])
    if comp1 <= 1 and others == 0 and comp2 == 0:
        return "easy"
    if (others <= 2 and comp1 <= 1 and comp2 == 0) or (comp1 <= 2 and others < 2 and comp2 == 0):
        return "medium"
    if ((others > 2 and comp1 <= 2 and comp2 == 0)
            or (2 < comp1 <= 3 and others <= 2 and comp2 == 0)
            or (comp1 <= 1 and others == 0 and comp2 <= 1)):
        return "hard"
    return "extra"
