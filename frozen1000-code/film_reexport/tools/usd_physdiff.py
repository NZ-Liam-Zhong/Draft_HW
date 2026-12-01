#!/usr/bin/env python3
"""usd_physdiff.py OLD.usda NEW.usda [--atol 1e-4] [--rtol 1e-4]
Attribute-level diff of two text USD scenes (film/released bundle vs a fresh export-only run).
Key = prim path + attribute name; numbers compared with tolerance (settle noise). Prints JSON:
{changed_attrs: {attr_name: n}, added: {...}, removed: {...}, max_abs: {...}, prims_added, prims_removed}.
Classification (cosmetic vs physics) is done by the caller from the attr names; nothing is dropped here."""
import re, sys, json, math, argparse
ap = argparse.ArgumentParser(); ap.add_argument("old"); ap.add_argument("new")
ap.add_argument("--atol", type=float, default=1e-4); ap.add_argument("--rtol", type=float, default=1e-4)
a = ap.parse_args()
DEF = re.compile(r'^\s*(def|over|class)\s+(?:\w+\s+)?"([^"]+)"')
ATTR = re.compile(r'^\s*(?:uniform\s+|custom\s+)*([\w:\[\]]+)\s+([\w:.]+)(?:\.connect|\.timeSamples)?\s*=\s*(.*)$')
NUM = re.compile(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|inf|nan')

def parse(fn):
    out, prims, stack, pend, cur = {}, set(), [], None, None
    with open(fn, errors="replace") as f:
        lines = iter(f)
        for ln in lines:
            s = ln.strip()
            if cur is not None:                     # continuation of a multi-line value
                cur[1].append(s)
                if cur[2] <= 0 or (s.count("[") + s.count("(") - s.count("]") - s.count(")") + cur[2]) <= 0:
                    out[cur[0]] = " ".join(cur[1]); cur = None
                else: cur[2] += s.count("[") + s.count("(") - s.count("]") - s.count(")")
                continue
            m = DEF.match(ln)
            if m: pend = m.group(2); continue
            if s.startswith("{"):
                stack.append(pend or "?"); prims.add("/".join(x for x in stack if x != "#")); pend = None; continue
            if s.endswith("{"):                     # dictionary value (customData = {, dictionary x = {): nesting only
                stack.append("#"); continue
            if s.startswith("}"):
                if stack: stack.pop()
                continue
            m = ATTR.match(ln)
            if m and stack:
                key = "/".join(x for x in stack if x != "#") + "." + m.group(2); val = m.group(3)
                depth = val.count("[") + val.count("(") - val.count("]") - val.count(")")
                if depth > 0: cur = [key, [val], depth]
                else: out[key] = val
    return out, prims

def same(x, y):
    if x == y: return True, 0.0
    nx, ny = NUM.findall(x), NUM.findall(y)
    if len(nx) != len(ny) or NUM.sub("#", x) != NUM.sub("#", y): return False, None
    worst = 0.0
    for p, q in zip(nx, ny):
        try: p, q = float(p), float(q)
        except ValueError: return False, None
        if math.isnan(p) and math.isnan(q): continue
        d = abs(p - q)
        if d > a.atol + a.rtol * max(abs(p), abs(q)): return False, d
        worst = max(worst, d)
    return True, worst

o, po = parse(a.old); n, pn = parse(a.new)
name = lambda k: k.rsplit(".", 1)[1] if "." in k.rsplit("/", 1)[-1] else k
res = {"changed_attrs": {}, "added": {}, "removed": {}, "max_abs": {}, "examples": {},
       "prims_added": len(pn - po), "prims_removed": len(po - pn), "n_old": len(o), "n_new": len(n)}
for k in o.keys() | n.keys():
    an = k.rsplit(".", 1)[-1]
    if "/Robots/" in k: an = "Robots|" + an   # robot arm prims kept apart (their joint friction is the robot model, not the scene)
    if k not in o: res["added"][an] = res["added"].get(an, 0) + 1; continue
    if k not in n: res["removed"][an] = res["removed"].get(an, 0) + 1; continue
    ok, d = same(o[k], n[k])
    if not ok:
        res["changed_attrs"][an] = res["changed_attrs"].get(an, 0) + 1
        if d is not None: res["max_abs"][an] = max(res["max_abs"].get(an, 0), d)
        res["examples"].setdefault(an, [k, o[k][:120], n[k][:120]])
print(json.dumps(res, indent=1, sort_keys=True))
