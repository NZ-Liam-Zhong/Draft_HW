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


import shutil
tr=json.loads((S/"doab/task_rss.json").read_text())
bk=S/"doab/task_rss.json.pre_fx4d"
if not bk.exists(): shutil.copy(S/"doab/task_rss.json",bk)
tr=json.loads(bk.read_text())
right=np.array([1.0,0,0]); VWHY="no scene camera; default left = world -x (comp_ord convention). Check: compartment 1 is the one holding tray_initial_part_1/2, which the source evidence calls the leftmost compartment"
comps,_=compartments("yellow_bin_tray"); R,o=mat(body["yellow_bin_tray"])
for k in comps:
    cx,cy=(k["lo"][0]+k["hi"][0])/2,(k["lo"][1]+k["hi"][1])/2; k["side"]=float((np.array([cx,cy,k["floor"]])@R+o)@right)
comps.sort(key=lambda k:k["side"]); assert len(comps)==5
# first compartment must hold the initial parts
for n in ["tray_initial_part_1","tray_initial_part_2"]:
    _,ob=mat(body[n]); pl=(ob-o)@np.linalg.inv(R); k=comps[0]; assert k["lo"][0]<pl[0]<k["hi"][0] and k["lo"][1]<pl[1]<k["hi"][1], n
ZTOP_C1=-0.034+0.096   # fx4d z tweak for compartment-1 checks (4th part rests on the full row)
add=[]; cover={}
for i in range(1,7):
    a=f"part_{i}"; n=1 if i<=4 else 2
    Tt=col_tris(body[a]); Ta=Tt.reshape(-1,3); cen=Ta.mean(0); ev,V=np.linalg.eigh(np.cov((Ta-cen).T)); Pj=(Ta-cen)@V
    half=(Pj.max(0)-Pj.min(0))/2; hmin=float(min(half)); hz=float(2*half.max()); thin=int(np.argmin(half))
    allc=[{"xy_ranges":[round(q["lo"][0]+hmin,4),round(q["lo"][1]+hmin,4),round(q["hi"][0]-hmin,4),round(q["hi"][1]-hmin,4)],
           "z_range":[round(q["floor"]-0.005,4),round(q["floor"]+hz+0.01,4)]} for q in comps]
    zt=None
    if n==1:
        zt=allc[0]["z_range"][1]
        for q in allc: q["z_range"][1]=round(ZTOP_C1,4)
    region={"frame":body["yellow_bin_tray"],"compartments":allc,"ordinal":n,"view_right_world":[1.0,0.0,0.0],
            "convention":"compartment boxes in the container BODY frame; ordinal counted left to right along view_right_world from the container pose at measurement time","view_right_source":VWHY}
    if zt is not None: region["z_tweak_fixer4d"]={"old_z_top":zt,"new_z_top":round(ZTOP_C1,4),"why":"compartment 1 holds 2 initial + 4 parts; only 3 fit standing beside the initial pair (8.5 cm free, 2.34 cm discs), so the 4th rests on the row; its origin is at floor+8.4 cm"}
    add.append({"measure":"containment","args":{"a":body[a],"b":region},"op":">=","value":1.0,"hold_s":1.0,"comp_fixer2":True,"predicate":"Inside","pred_args":[a,"yellow_bin_tray"],
                "source":f"fixer4d compartment conversion (comp_ord precedent): task text puts part_1-4 in the first and part_5-6 in the second compartment; compartment {n} of 5 from the left along view_right_world, compartments from the tray's collision height map"})
    cover[f"Inside({a},yellow_bin_tray)"]=f"containment in compartment {n}/5"
    if i in (1,5):
        bb=Ta.max(0)-Ta.min(0); ax=int(np.argmin(bb)); la=[0.0,0.0,0.0]; la[ax]=1.0   # body-bbox thin axis (PCA tilts on the slotted mesh)
        print(a,"body bbox extents",bb.round(4),"PCA thin",V[:,thin].round(3))
        add.append({"measure":"upright","args":{"a":body[a],"local_axis":la,"unsigned":True},"op":"<=","value":round(math.sin(math.radians(15)),4),"hold_s":1.0,"comp_fixer2":True,"predicate":"Upright","pred_args":[a],
                    "source":"fixer4d (7b2a8919/c780c43d precedent): 'upright' for a disc-like part = standing on edge (thin axis within 15 deg of horizontal), as the task's 'upright row alongside the two initially present parts' and the standing initial parts; the converted tilt-of-local-z check meant lying flat"})
        cover[f"Upright({a})"]="upright = standing on edge (disc precedent)"
# OnTop(tray, floor) -> support is tray_support_stand
stand=body["tray_support_stand"]; Rs,os_=mat(stand); Ts=col_tris(stand).reshape(-1,3); W=Ts@Rs+os_
stand_top=float(W[:,2].max()); floor_top=0.0
keep=[]; ontop_old=[]
for x in tr["success"]["checks"]:
    pa=x.get("pred_args") or []
    if x.get("predicate")=="Inside" or (x.get("predicate")=="Upright" and pa[0] in ("part_1","part_5")): 
        tr.setdefault("replaced_by_compartment_fixer4d",[]).append(x); continue
    if x.get("predicate")=="OnTop" and pa==["yellow_bin_tray","floor"]:
        ontop_old.append(json.loads(json.dumps(x)))
        if x["measure"]=="containment":
            b=x["args"]["b"]; fz=mat(body["floor"])[1][2]
            dz=stand_top-floor_top  # same band above the support top
            b["frame"]=stand; sz=os_[2]
            b["z_range"]=[round(b["z_range"][0]+fz-sz+dz,4),round(b["z_range"][1]+fz-sz+dz,4)]
            lo=Ts.min(0); hi=Ts.max(0); b["xy_ranges"]=[round(float(lo[0]),4),round(float(lo[1]),4),round(float(hi[0]),4),round(float(hi[1]),4)]
        else:
            x["value"]=round(x["value"]+stand_top-floor_top,4)
        x["pred_args"]=["yellow_bin_tray","tray_support_stand"]
        x["source"]=x["source"]+" | fixer4d: support retargeted floor -> tray_support_stand (the tray rests on its stand; task: tray 'rests on a stable surface'), same band above the support top"
    keep.append(x)
tr["ontop_retarget_fixer4d"]={"old":ontop_old,"stand_top_world_z":stand_top}
tr["success"]["checks"]=keep+add
tr.setdefault("native_coverage_fixer4d",{}).update(cover)
(S/"doab/task_rss.json").write_text(json.dumps(tr,indent=1))
for c in tr["success"]["checks"]:
    b=c["args"].get("b"); print(c["measure"],c["predicate"],c["pred_args"],c["op"],c["value"], (b.get("ordinal"),b["compartments"][b["ordinal"]-1]) if isinstance(b,dict) and "compartments" in b else b, c["args"].get("local_axis"))
