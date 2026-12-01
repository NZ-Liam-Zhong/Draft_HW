"""Moved Level 2 checks (task.json "level2_checks_*") as their own operation groups (L2g 2026-11-14).

One group per moved predicate (one entry of a level2_checks_* list), numbered AFTER the Level 1 groups of
l2op_common.groups(): K = n_L1 + j, j in level2.py's order (sorted task keys, then list order). L1 group numbers are
never changed. Pure python (task.json only); used by scene_facts.py, run_gap.py, batch_gap.py (plan), author.py.

Judging (run_gap.py): level2.py 576a231e reports result["level2_checks"] rows {key, predicate, pass, ...}; an entry
with a "checks" list of n > 1 checks is expanded to predicates "<name>[i]". A moved group passes only if EVERY row
of its predicate has pass True (pass None = unscored, never assumed passed) and the row count matches the entry."""
import re


def moved_entries(task):
    """[{key, predicate, clause, checks:[check dict...], unreadable}] in level2.py's order."""
    out = []
    for k in sorted(task or {}):
        if not (k.startswith("level2_checks") and isinstance(task[k], list)):
            continue
        for e in task[k]:
            if not isinstance(e, dict):
                continue
            if isinstance(e.get("check"), dict):
                cs, bad = [e["check"]], False
            elif isinstance(e.get("checks"), list):
                cs, bad = [c for c in e["checks"] if isinstance(c, dict)], False
            else:
                cs, bad = [], True          # level2.py reports it unscored: the group can never pass, never dropped
            out.append({"key": k, "predicate": e.get("predicate"), "clause": e.get("clause"), "checks": cs,
                        "unreadable": bad})
    return out


def moved_groups(task, n_l1):
    """Moved groups with their K (n_l1 = number of Level 1 strict groups of the scene)."""
    return [dict(m, kind="moved", group=n_l1 + j) for j, m in enumerate(moved_entries(task))]


def row_predicates(m):
    """The level2_checks row predicate names level2.py writes for moved entry m."""
    n = len(m["checks"])
    if n > 1:
        return [f"{m['predicate']}[{i}]" for i in range(n)]
    return [m["predicate"]]


def find(task, n_l1, key, predicate):
    """The moved group with this key/predicate in the CURRENT task (numbering may have moved), else None."""
    return next((g for g in moved_groups(task, n_l1) if g["key"] == key and g["predicate"] == predicate), None)


def judge(rows, m, finite, valid_strict, valid_relaxed):
    """Verdict of moved group m from level2.py's result["level2_checks"] rows."""
    want = row_predicates(m)
    base = re.escape(str(m["predicate"]))
    mine = [r for r in rows or [] if r.get("key") == m["key"]
            and (r.get("predicate") in want or re.fullmatch(base + r"\[\d+\]", str(r.get("predicate"))))]
    n_exp = max(1, len(m["checks"]))
    complete = len(mine) == n_exp
    ok = complete and all(r.get("pass") is True for r in mine)
    unscored = [r.get("predicate") for r in mine if r.get("pass") is None]
    failed = [r.get("predicate") for r in mine if r.get("pass") is False]
    return {"ok": ok, "pass_strict": bool(ok and finite and valid_strict),
            "pass_relaxed": bool(ok and finite and valid_relaxed), "rows_found": len(mine), "rows_expected": n_exp,
            "unscored": unscored, "failed": failed,
            "rows": [{x: r.get(x) for x in ("predicate", "pass", "value", "detail", "semantics", "unscored_keys")}
                     for r in mine]}


def describe(m):
    return f"Level 2 moved predicate {m['key']}[{m['predicate']}]: {m.get('clause') or ''}".strip()
