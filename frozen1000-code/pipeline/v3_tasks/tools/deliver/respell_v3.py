"""Respell a v3 rewrite's NEEDS_MEASURE:<name> placeholders as grader v3 measures (pure python, no Isaac).

    python3 respell_v3.py <in task.json> <out task.json> [--settle-s 4.0]

count  {group: "pink_" | "spoon_*" | [names], sub_check: "containment(b=bin)" | {measure, args, op, value}}
       -> count {prefix | items, check: {measure, args, op, value}}; a sub-check without op/value gets
          containment ">= 1.0" (rigid origin / soft point share), on ">= 0.5", others refused (left as is)
apart  {a, b[, no_contact]} (== true)          -> apart  > 0.002
side_of {a, b[, frame]} == "left"|...           -> side_of {side} > 0.0
on     {a, b[, min_footprint_overlap 0.5]}      -> on >= min_footprint_overlap
joint_closed {a, joint} op v                    -> joint_position (same args / op / value)
Anything else stays NEEDS_MEASURE (listed). Adds task settle_s when absent. Prints one JSON line of what changed.
"""
import copy
import json
import re
import sys

SUB = re.compile(r"^\s*(\w+)\s*\((.*)\)\s*$")


def parse_sub(s):
    if isinstance(s, dict):
        return copy.deepcopy(s)
    m = SUB.match(str(s))
    if not m:
        raise ValueError(f"sub_check {s!r} not understood")
    args = {}
    for part in [p for p in m.group(2).split(",") if p.strip()]:
        k, v = part.split("=", 1)
        v = v.strip().strip("'\"")
        try:
            v = json.loads(v)
        except Exception:  # noqa: BLE001
            pass
        args[k.strip()] = v
    return {"measure": m.group(1), "args": args}


def respell(c, notes):
    m = str(c.get("measure", ""))
    if not m.startswith("NEEDS_MEASURE:"):
        return c
    name, a = m.split(":", 1)[1], dict(c.get("args") or {})
    out = {k: v for k, v in c.items() if k not in ("measure", "args", "op", "value")}
    if name == "count":
        g = a.pop("group", None) if "group" in a else a.pop("a", None)
        sub = parse_sub(a.pop("sub_check", a.pop("check", None)))
        if "op" not in sub:
            if sub["measure"] == "containment":
                sub.update(op=">=", value=1.0)
            elif sub["measure"] == "on":
                sub.update(op=">=", value=0.5)
            else:
                raise ValueError(f"count sub-check {sub['measure']} without op/value")
            notes.append(f"count sub-check default {sub['measure']} {sub['op']} {sub['value']}")
        args = {"check": sub}
        if isinstance(g, list):
            args["items"] = g
        else:
            args["prefix"] = str(g).rstrip("*")
        if a:
            raise ValueError(f"count args {sorted(a)} not respelled")
        return {"measure": "count", "args": args, "op": c.get("op", ">="), "value": c.get("value"), **out}
    if name == "apart":
        a.pop("no_contact", None)
        return {"measure": "apart", "args": {"a": a["a"], "b": a["b"]}, "op": ">", "value": 0.002, **out}
    if name == "side_of":
        side = c.get("value")
        return {"measure": "side_of", "args": {**{k: v for k, v in a.items() if k in ("a", "b", "frame")}, "side": side},
                "op": ">", "value": 0.0, **out}
    if name == "on":
        thr = float(a.pop("min_footprint_overlap", 0.5))
        return {"measure": "on", "args": {k: v for k, v in a.items() if k in ("a", "b", "support_gap_m")}, "op": ">=",
                "value": thr, **out}
    if name == "joint_closed":
        return {"measure": "joint_position", "args": a, "op": c.get("op"), "value": c.get("value"), **out}
    raise ValueError(f"no respelling for {m}")


def main():
    src, dst = sys.argv[1], sys.argv[2]
    settle = float(sys.argv[sys.argv.index("--settle-s") + 1]) if "--settle-s" in sys.argv else 4.0
    t = json.load(open(src))
    notes, left = [], []
    for where in ("success", "detail_checks"):
        lst = (t.get("success") or {}).get("checks") if where == "success" else t.get("detail_checks")
        if not lst:
            continue
        for i, c in enumerate(lst):
            try:
                lst[i] = respell(c, notes)
            except (ValueError, KeyError) as exc:
                left.append(f"{where}[{i}] {c.get('measure')}: {exc}")
    t.setdefault("settle_s", settle)
    json.dump(t, open(dst, "w"), indent=2)
    print(json.dumps({"src": src, "dst": dst, "notes": notes, "left_unrespelled": left}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
