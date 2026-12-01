"""comp_conv.py PKG_STAGED [--dry] : measured conversion of the compartment voter family (fixer2, 2026-11-13).
inside_<ord>_compartment[_upright|_of], packed_upright_in_compartment_<n>_of, inside_leftmost_compartment_of, inside_middle_...:
  1. the container's compartments from its COLLISION: a body-frame height map (vertical rays, 2 mm grid); floor cells
     (within 8 mm of the lowest floor) split by divider walls; connected floor regions >= 4 cm^2 are compartments;
  2. ordinal = order from the LEFT as the scene camera sees it (projection on the camera's right vector, world);
     'middle' = the centre one of an odd count;
  3. check = containment of the part's origin in that compartment's box (container body frame, shrunk by the part's
     min half-width, z from floor to floor + part height + 1 cm), plus upright(part) >= cos 5 deg for *_upright.
The converter's own Inside(part, container) for the same pair is replaced (the compartment is inside the container; its free-floor box was one compartment-sized rectangle, often the wrong one)."""
import json, math, re, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
from scipy import ndimage
S = Path(sys.argv[1]); dry = "--dry" in sys.argv
VR = [float(x) for x in sys.argv[sys.argv.index("--view-right") + 1].split(",")] if "--view-right" in sys.argv else None
FTOL = float(sys.argv[sys.argv.index("--floor-tol") + 1]) if "--floor-tol" in sys.argv else 0.008   # fixer2j: a floor tilted in the body frame (e77b, 8 deg) needs more than 8 mm
VWHY = sys.argv[sys.argv.index("--view-why") + 1] if "--view-why" in sys.argv else "scene camera"
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
info = json.loads((S / "doab/doab_info.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
B = t["native_object_bindings"]; body = {k: v["body_paths"][0] for k, v in B.items() if v and v.get("body_paths")}
ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "leftmost": 1}
def mat(path):
    M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(path))); return M[:3, :3], M[3, :3]
def col_tris(path):
    R0, o0 = mat(path); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(path)))); T = []
    for p in Usd.PrimRange(st.GetPrimAtPath(path)):
        if p.IsA(UsdGeom.Mesh) and p.HasAPI(UsdPhysics.CollisionAPI):
            m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(p)) @ Minv))[:, :3]
            cnt = m.GetFaceVertexCountsAttr().Get(); idx = m.GetFaceVertexIndicesAttr().Get(); k = 0
            for c in cnt:
                for j in range(1, c - 1): T.append(L[[idx[k], idx[k + j], idx[k + j + 1]]])
                k += c
    return np.array(T)
def top_hit(T, x, y):
    a = T[:, 0, :2]; u = T[:, 1, :2] - a; w = T[:, 2, :2] - a; d = np.array([x, y]) - a
    det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; ok = np.abs(det) > 1e-15
    s = np.divide(d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0], det, out=np.zeros(len(det)), where=ok)
    r = np.divide(u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0], det, out=np.zeros(len(det)), where=ok)
    ok &= (s >= 0) & (r >= 0) & (s + r <= 1)
    z = T[:, 0, 2] + s * (T[:, 1, 2] - T[:, 0, 2]) + r * (T[:, 2, 2] - T[:, 0, 2])
    return z[ok].max() if ok.any() else np.nan
def compartments(cont):
    T = col_tris(body[cont]); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    xs = np.arange(lo[0], hi[0], 0.002); ys = np.arange(lo[1], hi[1], 0.002)
    H = np.array([[top_hit(T, x, y) for y in ys] for x in xs])
    floor = np.nanpercentile(H, 5); mask = (H < floor + FTOL) & np.isfinite(H)
    lab, n = ndimage.label(ndimage.binary_erosion(mask, iterations=1))
    comps = []
    for i in range(1, n + 1):
        ii, jj = np.where(lab == i)
        if len(ii) * 4e-6 < 4e-4: continue
        comps.append({"lo": [xs[ii.min()] - 0.002, ys[jj.min()] - 0.002], "hi": [xs[ii.max()] + 0.002, ys[jj.max()] + 0.002], "floor": float(floor), "cells": int(len(ii))})
    return comps, (lo, hi)
def cam_right():
    cams = info.get("cameras") or []
    for c in (cams if isinstance(cams, list) else cams.values()):
        if isinstance(c, dict) and c.get("path"):
            R, o = mat(c["path"]); return R[0]   # USD camera: local +x = image right
    for p in st.Traverse():
        if p.IsA(UsdGeom.Camera):
            R, o = mat(str(p.GetPath())); print("camera", p.GetPath()); return R[0]
    print("NO CAMERA: left = world -x"); return np.array([1.0, 0, 0])
right = np.array(VR, float) if VR else cam_right()
voters = t["success_conditions"].get("voter_checked_clauses", [])
# fixer2j PROSE variant: the native goal is plain inside(part, bin); the compartment ordinals are only in the retained source
# final clauses. --map JSON {part: predicate_name} builds the same voter literals from that prose (source recorded per check).
if "--map" in sys.argv:
    MP = json.loads(Path(sys.argv[sys.argv.index("--map") + 1]).read_text()); CONT = MP.pop("_container"); PSRC = MP.pop("_source"); VIEWS = MP.pop("_view", {})
    voters = [{"predicate": (pr[0] if isinstance(pr, list) else pr), "source_literal": {"subject": a, "object": (pr[1] if isinstance(pr, list) else CONT)}} for a, pr in MP.items()]
pat = re.compile(r"(?:inside_|packed_upright_in_)(first|second|third|fourth|fifth|sixth|leftmost|middle|compartment_(\d+))?_?compartment(?:_(\d+))?(_upright|_of)*")
cache = {}; add = []; cover = {}
for v in voters:
    pr = v["predicate"]; lit = v.get("source_literal") or {}; a, c = lit.get("subject"), lit.get("object")
    m = re.match(r"(inside|packed_upright_in)_(?:(first|second|third|fourth|fifth|sixth|leftmost|middle)_compartment|compartment_(\d+))(_upright)?(_of)?(_upright)?$", pr)
    if not m or a not in body or c not in body: continue
    if c not in cache:
        comps, _ = compartments(c); R, o = mat(body[c])
        rgt = np.array(VIEWS[c][0], float) if "--map" in sys.argv and c in VIEWS else right
        for k in comps:   # order by the camera's left-right (world projection of the compartment centre)
            cx, cy = (k["lo"][0] + k["hi"][0]) / 2, (k["lo"][1] + k["hi"][1]) / 2
            k["side"] = float((np.array([cx, cy, k["floor"]]) @ R + o) @ rgt)
        comps.sort(key=lambda k: k["side"]); cache[c] = comps
    comps = cache[c]
    word = m.group(2); num = m.group(3)
    n = int(num) if num else (len(comps) // 2 + 1 if word == "middle" else ORD.get(word))
    upright = bool(m.group(4) or m.group(6) or pr.startswith("packed_upright"))
    if not n or n > len(comps): cover[f"{pr}({a},{c})"] = f"UNRESOLVED: {len(comps)} compartments found"; continue
    k = comps[n - 1]
    # part size in its body frame
    # extents along the mesh principal axes (PCA, area-weighted triangle centroids + vertices): meshes can sit tilted
    # 12-15 deg in their body frame (7ef6), so body-axis extents overstate the thickness and pick the wrong thin axis
    Tt = col_tris(body[a]); Ta = Tt.reshape(-1, 3)
    Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(body[a]))); Ta = Ta @ Mb[:3, :3] @ np.linalg.inv(Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=1, keepdims=True))   # body frame WITH the part scale ops (fixer2b thickness fixes)
    cen = Ta.mean(0)
    ev, V = np.linalg.eigh(np.cov((Ta - cen).T)); Pj = (Ta - cen) @ V
    half = (Pj.max(0) - Pj.min(0)) / 2; hmin = float(min(half)); hz = float(2 * half.max())
    # a disc-like part (one thin axis, two equal large ones): "seated upright in a row" = standing ON EDGE (thin axis horizontal),
    # like the tray's pre-placed parts (L1 agent finding, c780c43d / 7b2a8919): flat is the source's failure condition
    srt = np.sort(half); disc = srt[0] < 0.6 * srt[1] and srt[2] < 1.25 * srt[1]; thin = int(np.argmin(half))
    xy = [k["lo"][0] + hmin, k["lo"][1] + hmin, k["hi"][0] - hmin, k["hi"][1] - hmin]
    # fixer2g ORDINAL variant: every compartment, same per-part shrink and z window; the evaluator picks the n-th from the left
    # as the viewer sees the container in its FINAL pose (coordinator decision (A) for 9e7e: a dynamic bin)
    allc = [{"xy_ranges": [round(q["lo"][0] + hmin, 4), round(q["lo"][1] + hmin, 4), round(q["hi"][0] - hmin, 4), round(q["hi"][1] - hmin, 4)],
             "z_range": [round(q["floor"] - 0.005, 4), round(q["floor"] + hz + 0.01, 4)]} for q in comps]
    region = {"frame": body[c], "compartments": allc, "ordinal": ("middle" if word == "middle" else n), "view_right_world": [round(float(x), 4) for x in (VIEWS[c][0] if "--map" in sys.argv and c in VIEWS else right)],
              "convention": "compartment boxes in the container BODY frame; ordinal counted left to right along view_right_world from the container pose at measurement time",
              "view_right_source": (VIEWS[c][1] if "--map" in sys.argv and c in VIEWS else VWHY)}
    add.append({"measure": "containment", "args": {"a": body[a], "b": region}, "op": ">=", "value": 1.0, "hold_s": 1.0, "comp_fixer2": True,
                "predicate": pr, "pred_args": [a, c], "source": ("fixer2j from retained source clause: " + PSRC + "; " if "--map" in sys.argv else "") + f"fixer2 compartment conversion: compartment {n} of {len(comps)} from the left as seen along view_right_world in the FINAL pose (fixer2g ordinal form; " + VWHY + "), compartments from the container's collision height map"})
    if upright and disc:
        la = [round(float(x), 5) for x in V[:, thin]]   # PCA thin axis in the body frame
        add.append({"measure": "upright", "args": {"a": body[a], "local_axis": la, "unsigned": True}, "op": "<=", "value": round(math.sin(math.radians(15)), 4), "hold_s": 1.0, "comp_fixer2": True,
                    "predicate": pr, "pred_args": [a], "source": "fixer2 compartment conversion: 'upright' for a disc-like part = standing on edge (its thin axis within 15 deg of horizontal), as the pre-placed parts stand; lying flat is the source's failure"})
    elif upright:
        add.append({"measure": "upright", "args": {"a": body[a]}, "op": ">=", "value": round(math.cos(math.radians(5)), 5), "hold_s": 1.0, "comp_fixer2": True,
                    "predicate": pr, "pred_args": [a], "source": "fixer2 compartment conversion: upright part of the predicate"})
    cover[f"{pr}({a},{c})"] = f"containment check in compartment {n}/{len(comps)}" + (" + upright check" if upright else "")
print(json.dumps({c: [{kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in k.items()} for k in v] for c, v in cache.items()})[:1500])
print(json.dumps(cover, indent=0)[:2000])
if not dry:
    pairs = {tuple(x["pred_args"]) for x in add if x["measure"] == "containment"}; ups = {x["pred_args"][0] for x in add if x["measure"] == "upright"}
    keep = []
    for x in tr["success"]["checks"]:
        if x.get("comp_fixer2"): continue
        pa = tuple(x.get("pred_args") or [])
        if x["measure"] == "containment" and x.get("predicate") == "Inside" and pa in pairs:
            tr.setdefault("replaced_by_compartment_fixer2", []).append({"predicate": "Inside", "pred_args": list(pa), "old_region": x["args"].get("b")}); continue
        if x["measure"] == "upright" and len(pa) == 1 and pa[0] in ups: continue   # same upright, now part of the compartment predicate
        keep.append(x)
    tr["success"]["checks"] = keep + add
    tr.setdefault("native_coverage_fixer2", {}).update(cover)
    (S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print("added", len(add))
