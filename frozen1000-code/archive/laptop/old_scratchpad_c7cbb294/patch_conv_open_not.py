from pathlib import Path
p = Path.home() / "rss/fixes/convert_eval.py"; s = p.read_text()
if "def _open_checks" in s:
    print("already"); raise SystemExit
# 1. normalise predicates: Not(cond) -> cond with negate flag; skip args-less safely; Open handled separately
old = "    skipped = [p for p in preds if any(x not in body for x in p['args'])]  # fix-VM copy: deformable args"
assert s.count(old) == 1
new = """    preds = [dict(p["condition"], negate=True) if p.get("predicate") == "Not" and isinstance(p.get("condition"), dict) else p
             for p in preds]  # fix-VM copy (2026-11-12): Not(P) -> P negated
    opens = [p for p in preds if p.get("predicate") == "Open"]
    preds = [p for p in preds if p.get("predicate") != "Open" and p.get("args")]
    skipped = [p for p in preds if any(x not in body for x in p['args'])]  # fix-VM copy: deformable args"""
s = s.replace(old, new)
# 2. negation: containment op/value
old2 = """        checks.append({'measure': 'containment', 'args': {'a': body[a], 'b': region}, 'op': '>=', 'value': 1.0,
                       'hold_s': 1.0, 'source': src, 'predicate': P, 'pred_args': p['args']})"""
assert s.count(old2) == 1
new2 = """        neg = bool(p.get('negate'))
        checks.append({'measure': 'containment', 'args': {'a': body[a], 'b': region}, 'op': '<' if neg else '>=',
                       'value': 0.5 if neg else 1.0, 'hold_s': 1.0, 'source': src + (' NEGATED (Not)' if neg else ''),
                       'predicate': ('Not' + P) if neg else P, 'pred_args': p['args']})"""
s = s.replace(old2, new2)
old3 = "        if P == 'OnTop':\n            checks.append({'measure': 'height'"
assert s.count(old3) == 1
s = s.replace(old3, "        if P == 'OnTop' and not p.get('negate'):\n            checks.append({'measure': 'height'")
# 3. Open(x): every movable revolute joint of x's asset at least halfway open (capped at 90 deg) from its lower limit
old4 = "    task = {'task': d['task'],"
assert s.count(old4) == 1
new4 = """    checks += _open_checks(stage, B, opens)
    task = {'task': d['task'],"""
s = s.replace(old4, new4)
helper = '''

def _open_checks(stage, B, opens):
    """fix-VM extension (2026-11-12): Open(x) -> joint_position >= lower + min(90 deg, half the range) for every
    revolute joint under x's asset root whose range is not degenerate (fixed flaps are skipped)."""
    out = []
    for p in opens:
        obj = p["args"][0]; root = (B.get(obj) or {}).get("asset_root")
        if not root:
            continue
        for q in Usd.PrimRange(stage.GetPrimAtPath(root)):
            if not q.IsA(UsdPhysics.RevoluteJoint):
                continue
            j = UsdPhysics.RevoluteJoint(q); lo, hi = j.GetLowerLimitAttr().Get(), j.GetUpperLimitAttr().Get()
            if lo is None or hi is None or hi - lo < 5.0:
                continue
            thr = math.radians(lo + min(90.0, 0.5 * (hi - lo)))
            out.append({"measure": "joint_position", "args": {"a": obj, "joint": str(q.GetPath())}, "op": ">=",
                        "value": round(thr, 4), "units": "rad", "hold_s": 1.0, "predicate": "Open", "pred_args": [obj],
                        "source": f"Open: revolute {q.GetName()} at least halfway open (capped 90 deg) of [{lo:.1f}, {hi:.1f}] deg"})
    return out
'''
i = s.index("\ndef main(")
s = s[:i] + helper + s[i:]
compile(s, str(p), "exec"); p.write_text(s); print("patched")
