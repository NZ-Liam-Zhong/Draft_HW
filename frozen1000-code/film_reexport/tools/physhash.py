#!/usr/bin/env python3
"""physhash.py SCENE.usda [--list OUT.txt] -> JSON {version, hash, n_attrs, n_prims, excluded}
physhash_v1 (coordinator 00:34Z/00:35Z physics-diff skip, CONSERVATIVE): every prim (path) and EVERY authored attribute is hashed
(physics:/physx*/rss:* schemas, apiSchemas, masses, joints/drives/limits/friction, materials and bindings, collision approx/offsets,
deformable params, mechanism descriptors, points/extent/xformOps of ALL prims, collision or not, plus robot prims) EXCEPT names that are
certainly not simulated: doc/comment strings, display colour/opacity, UV primvars, exporter version/provenance strings.
Numbers are normalised to 5 significant digits (|x|<1e-7 -> 0): a rounding-boundary flip only makes two exports look DIFFERENT (safe side).
Same parser as usd_physdiff.py (text USD)."""
import re, sys, json, hashlib, argparse
ap = argparse.ArgumentParser(); ap.add_argument("usda"); ap.add_argument("--list"); a = ap.parse_args()
VERSION = "physhash_v1"
EXCL = re.compile(r'^(doc|documentation|comment|primvars:displayColor|primvars:displayOpacity|primvars:st\w*|primvars:uv\w*|'
                  r'rss:(exporter|exporter_version|exporter_md5|provenance|export_utc|export_time|notes?))$')
DEF = re.compile(r'^\s*(def|over|class)\s+(\w+\s+)?"([^"]+)"')
ATTR = re.compile(r'^\s*(?:uniform\s+|custom\s+)*([\w:\[\]]+)\s+([\w:.]+)(?:\.connect|\.timeSamples)?\s*=\s*(.*)$')
NUM = re.compile(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
def norm(v):
    def r(m):
        x = float(m.group(0)); return "0" if abs(x) < 1e-7 else f"{x:.5g}"
    return NUM.sub(r, " ".join(v.split()))
out, prims, excl, stack, pend, cur = {}, set(), {}, [], None, None
with open(a.usda, errors="replace") as f:
    for ln in f:
        s = ln.strip()
        if cur is not None:
            cur[1].append(s); cur[2] += s.count("[") + s.count("(") - s.count("]") - s.count(")")
            if cur[2] <= 0: out[cur[0]] = " ".join(cur[1]); cur = None
            continue
        m = DEF.match(ln)
        if m: pend = (m.group(3), (m.group(2) or "").strip()); continue
        if s.startswith("{"):
            nm, ty = pend or ("?", ""); stack.append(nm); prims.add("/".join(x for x in stack if x != "#") + "|" + ty); pend = None; continue
        if s.endswith("{"): stack.append("#"); continue
        if s.startswith("}"):
            if stack: stack.pop()
            continue
        m = ATTR.match(ln)
        if m and stack:
            name = m.group(2)
            if EXCL.match(name): excl[name] = excl.get(name, 0) + 1; continue
            # metadata of a prim being defined (between 'def "x" (' and '{', e.g. prepend apiSchemas) belongs to that prim
            path = "/".join(x for x in stack if x != "#") + ("/" + pend[0] if pend else "")
            key = path + "." + name + ":" + m.group(1); val = m.group(3)
            d = val.count("[") + val.count("(") - val.count("]") - val.count(")")
            if d > 0: cur = [key, [val], d]
            else: out[key] = val
lines = sorted(prims) + sorted(f"{k}={norm(v)}" for k, v in out.items())
h = hashlib.sha256("\n".join(lines).encode()).hexdigest()
if a.list: open(a.list, "w").write("\n".join(lines))
print(json.dumps({"version": VERSION, "hash": h, "n_attrs": len(out), "n_prims": len(prims), "excluded": excl}))
