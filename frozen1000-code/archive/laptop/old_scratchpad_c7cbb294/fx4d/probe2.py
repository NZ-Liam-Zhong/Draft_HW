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
S = Path(sys.argv[1]); dry = True
VR = [float(x) for x in sys.argv[sys.argv.index("--view-right") + 1].split(",")] if "--view-right" in sys.argv else None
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
    floor = np.nanpercentile(H, 5); mask = (H < floor + 0.008) & np.isfinite(H)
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


for n in ["tray_initial_part_1","tray_initial_part_2","part_1"]:
    M=np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(body[n]))); T=col_tris(body[n]).reshape(-1,3)
    W=np.c_[T,np.ones(len(T))]@M; print(n,"world bbox",W[:,:3].min(0).round(4),W[:,:3].max(0).round(4),"M3",M[:3,:3].round(3).tolist())
    p=st.GetPrimAtPath(body[n]); print("  kin",p.GetAttribute("physics:kinematicEnabled").Get(), "rb",p.GetAttribute("physics:rigidBodyEnabled").Get())
