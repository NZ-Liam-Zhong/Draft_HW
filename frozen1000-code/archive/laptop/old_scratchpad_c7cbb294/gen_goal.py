"""gen_goal.py PKG_STAGED OUT [--margin 0.004] [--drop 0] : scripted Level 1 goal (fixer2c). Every subject of a positive
containment check is translated (orientation kept) so its origin sits over the middle of the region (a grid when several
subjects share one region) with its lowest point `margin` above the region floor (frame origin + z_range[0]) + drop.
Supports are placed before what goes on them. Rigid subjects keyed by body prim, deformables by mesh prim."""
import json, sys, math, argparse
import numpy as np
from pxr import Usd, UsdGeom, Gf
ap = argparse.ArgumentParser(); ap.add_argument("pkg"); ap.add_argument("out")
ap.add_argument("--margin", type=float, default=0.004); ap.add_argument("--drop", type=float, default=0.0)
ap.add_argument("--floor", default="{}", help='json {subject_prim: absolute floor offset in frame z} overrides')
ap.add_argument("--skip", default="", help="comma list of subject prims to leave")
a = ap.parse_args(); floor_ovr = json.loads(a.floor); skip = set(filter(None, a.skip.split(",")))
t = json.load(open(f"{a.pkg}/doab/task_rss.json")); info = json.load(open(f"{a.pkg}/doab/doab_info.json"))
defs = set((info.get("deformable_subjects") or {}).values())
st = Usd.Stage.Open(f"{a.pkg}/scene.usda"); cache = UsdGeom.XformCache()
bb = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])
def origin(p): return np.array(cache.GetLocalToWorldTransform(st.GetPrimAtPath(p)).ExtractTranslation())
def extent(p):
    r = bb.ComputeWorldBound(st.GetPrimAtPath(p)).ComputeAlignedRange(); return np.array(r.GetMin()), np.array(r.GetMax())
moved = {}  # prim -> translation delta
regs = {}
for c in t["success"]["checks"]:
    if c.get("measure") != "containment" or c.get("op") != ">=": continue
    s = c["args"]["a"]; b = c["args"]["b"]
    if not isinstance(b, dict) or "xy_ranges" not in b or s in skip: continue
    key = b["frame"]   # one layout per frame (per-subject windows differ only by the subject's own size)
    regs.setdefault(key, {"b": b, "subs": []})
    if s not in regs[key]["subs"]: regs[key]["subs"].append(s)
under = lambda f, s: s == f or s.startswith(f + "/")
def mv(f):
    for k, d in moved.items():
        if under(f, k): return d
    return np.zeros(3)
def depth(key, seen=()):
    f = regs[key]["b"]["frame"]; d = 0
    for k2, r in regs.items():
        if k2 not in seen and any(under(f, x) for x in r["subs"]): d = max(d, 1 + depth(k2, seen + (key,)))
    return d
placed = []   # (lo_xy, hi_xy, top_z) of placed subjects: later ones overlapping in xy are stacked on top
for key in sorted(regs, key=depth):
    b = regs[key]["b"]; subs = regs[key]["subs"]; f = origin(b["frame"]) + mv(b["frame"])
    x0, y0, x1, y1 = b["xy_ranges"]; z0, z1 = b["z_range"]
    n = len(subs); cols = math.ceil(math.sqrt(n * max(x1 - x0, 1e-3) / max(y1 - y0, 1e-3))); cols = max(1, min(n, cols)); rows = math.ceil(n / cols)
    keep = []
    for s in subs:   # already satisfied at the authored pose (and its frame not moved): leave it
        o = origin(s) if s not in defs else (extent(s)[0] + extent(s)[1]) / 2; r = o - f
        if not any(under(b["frame"], k) for k in moved) and x0 <= r[0] <= x1 and y0 <= r[1] <= y1 and z0 <= r[2] <= z1: keep.append(s); print(s, "kept (satisfied)")
    subs = [s for s in subs if s not in keep]; n = len(subs)
    if not n: continue
    cols = math.ceil(math.sqrt(n * max(x1 - x0, 1e-3) / max(y1 - y0, 1e-3))); cols = max(1, min(n, cols)); rows = math.ceil(n / cols)
    for i, s in enumerate(subs):
        ci, ri = i % cols, i // cols
        tx = f[0] + x0 + (ci + 0.5) * (x1 - x0) / cols; ty = f[1] + y0 + (ri + 0.5) * (y1 - y0) / rows
        lo, hi = extent(s); o = origin(s); cen = (lo + hi) / 2
        ftop = extent(b["frame"])[1][2] + mv(b["frame"])[2]
        # region above the frame's top = OnTop (floor = support top); else a cavity (native rule: window from inner floor + 0.005)
        fl = f[2] + floor_ovr[s] if s in floor_ovr else (ftop if f[2] + z0 >= ftop - 0.004 else max(f[2] + z0 - 0.005, extent(b["frame"])[0][2] + mv(b["frame"])[2] + 0.008))
        if s in defs:   # move by mesh centre
            d = np.array([tx - cen[0], ty - cen[1], fl + a.margin + a.drop - lo[2]])
        else:           # origin over the target point
            d = np.array([tx - o[0], ty - o[1], fl + a.margin + a.drop - lo[2]])
        nlo, nhi = lo + d, hi + d
        for plo, phi, ptop, ps in placed:   # stack on anything already placed under this footprint
            if ps != s and nlo[0] < phi[0] and nhi[0] > plo[0] and nlo[1] < phi[1] and nhi[1] > plo[1] and nlo[2] < ptop:
                d[2] += ptop + a.margin - nlo[2]; nlo, nhi = lo + d, hi + d
        placed[:] = [q for q in placed if q[3] != s] + [(nlo, nhi, nhi[2], s)]
        moved[s] = d
        print(s, "->", np.round(o + d, 4).tolist(), "origin z in window" if z0 <= (o + d)[2] - f[2] <= z1 else "ORIGIN Z OUTSIDE WINDOW %.3f" % ((o + d)[2] - f[2]))
# negative containment (<= 0: removed/cleared from a support): set the subject down on the floor just past the region's +x edge
offs = [c for c in t["success"]["checks"] if c.get("measure") == "containment" and c.get("op") == "<=" and isinstance(c["args"].get("b"), dict)
        and "xy_ranges" in c["args"]["b"] and c["args"]["a"] not in skip and c["args"]["a"] not in moved]
fl_prim = (info["objects"].get("floor") or {}).get("body_prim")
for i, c in enumerate(offs):
    s, b = c["args"]["a"], c["args"]["b"]; f = origin(b["frame"]); x0, y0, x1, y1 = b["xy_ranges"]
    ftop = extent(fl_prim)[1][2] if fl_prim else 0.0
    lo, hi = extent(s); o = origin(s)
    tx = f[0] + max(x0, x1) + 0.08 + 0.05 * (i // 6); ty = f[1] + (y0 + y1) / 2 + 0.05 * (i % 6 - 2.5)
    moved[s] = np.array([tx - o[0], ty - o[1], ftop + a.margin - lo[2]]); print(s, "-> off support, floor", np.round(o + moved[s], 4).tolist())
# a moved frame carries what already sits on it only if that is also placed (it is, by order)
poses = {s: [float(v) for v in origin(s) + d] for s, d in moved.items()}
json.dump({"poses": poses, "joints": {}, "mechanisms": {}}, open(a.out, "w"), indent=1)
