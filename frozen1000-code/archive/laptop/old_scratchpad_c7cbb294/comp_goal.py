"""comp_goal.py PKG_STAGED OUT_GOAL [--gap 0.0015] : scripted Level 1 goal for the compartment family (fixer2b).
Each part with a comp_fixer2 containment check: stood ON EDGE in its compartment (PCA thin axis along the compartment's
long floor axis, mid axis vertical), packed in a row with `gap` between faces, the row starting after any kinematic body
already standing in that compartment (pre-placed parts), else at the compartment's +row end."""
import json, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf
S = Path(sys.argv[1]); out = sys.argv[2]; gap = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.0015
tr = json.loads((S / "doab/task_rss.json").read_text()); st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
W = lambda p: np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(p)))
def verts_world(path):
    out = []
    for q in Usd.PrimRange(st.GetPrimAtPath(path)):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); out.append((np.c_[P, np.ones(len(P))] @ np.array(xc.GetLocalToWorldTransform(q)))[:, :3])
    return np.vstack(out)
# group parts per compartment region
groups = {}
for c in tr["success"]["checks"]:
    if c.get("comp_fixer2") and c["measure"] == "containment":
        b = c["args"]["b"]; xy0 = b["xy_ranges"]; ck = (b["frame"], round((xy0[0] + xy0[2]) / 2, 2), round((xy0[1] + xy0[3]) / 2, 2))
        g = groups.setdefault(ck, {"xy": xy0, "zr": b["z_range"], "parts": []})
        g["xy"] = [min(g["xy"][0], xy0[0]), min(g["xy"][1], xy0[1]), max(g["xy"][2], xy0[2]), max(g["xy"][3], xy0[3])]; g["parts"].append(c["args"]["a"])
kin = [str(p.GetPath()) for p in st.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI) and p.GetAttribute("physics:kinematicEnabled").Get()]
poses = {}; report = []
for (frame, _, _), g in groups.items():
    xy, zr, parts = g["xy"], g["zr"], g["parts"]
    M = W(frame); R, o = M[:3, :3], M[3, :3]          # row-vector: world = local @ R + o
    # compartment box (unshrunk ~ shrunk by the part's half-thin): re-grow by the first part's half thickness later
    ax = 0 if (xy[2] - xy[0]) > (xy[3] - xy[1]) else 1; oth = 1 - ax
    floor = zr[0] + 0.005
    row_w = R[ax] / np.linalg.norm(R[ax]); up_w = R[2] / np.linalg.norm(R[2])
    # occupants: kinematic bodies whose world centre is inside this compartment (local box, before shrink, +-1 cm)
    occ = []
    for kp in kin:
        if kp == frame: continue
        V = verts_world(kp) if any(True for _ in [0]) else None
        cen = V.mean(0); loc = (cen - o) @ np.linalg.inv(R)
        if xy[0] - 0.015 <= loc[0] <= xy[2] + 0.015 and xy[1] - 0.015 <= loc[1] <= xy[3] + 0.015 and zr[0] - 0.01 <= loc[2] <= zr[1]:
            ext = (V - cen) @ row_w; occ.append((loc[ax] + ext.min(), loc[ax] + ext.max(), kp))
    dims = {}
    for a in parts:
        V = verts_world(a); c = V.mean(0); Mb = W(a); Rb, ob = Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=1, keepdims=True), Mb[3, :3]   # rotation only: scale ops stay baked in the verts
        Vl = (V - ob) @ np.linalg.inv(Rb); cl = Vl.mean(0); ev, E = np.linalg.eigh(np.cov((Vl - cl).T))
        Pj = (Vl - cl) @ E; ext = Pj.max(0) - Pj.min(0); dims[a] = (E, ext, cl, Rb)
    lo_end = xy[ax] - 0.0; hi_end = xy[ax + 2]
    # shrunk region: grow back by the parts' half thickness to get the wall-to-wall row span
    h0 = min(dims[a][1][0] for a in parts) / 2
    if occ:
        occ_lo = min(x[0] for x in occ); occ_hi = max(x[1] for x in occ)
        # the free side is the larger one
        if (occ_lo - (lo_end - h0)) > ((hi_end + h0) - occ_hi): cursor, sgn = occ_lo - gap, -1
        else: cursor, sgn = occ_hi + gap, +1
    else: cursor, sgn = hi_end + h0 - gap, -1
    cen_oth = (xy[oth] + xy[oth + 2]) / 2
    for a in parts:
        E, ext, cl, Rb = dims[a]; th = ext[0]
        loc = np.zeros(3); loc[ax] = cursor + sgn * th / 2; loc[oth] = cen_oth; loc[2] = floor + ext[1] / 2 + 0.002
        cursor += sgn * (th + gap)
        tgt = loc @ R + o
        # body->world rotation: thin->row, mid->up, big->row x up
        third = np.cross(row_w, up_w); A = np.stack([row_w, up_w, third])        # world dirs for E columns (rows here)
        # Rnew (row-vector convention: world = local @ Rnew): need E[:,k] @ Rnew = A[k]  => Rnew = inv(E^T) @ A = E @ A
        if np.linalg.det(E) < 0: E = E.copy(); E[:, 2] *= -1
        Rn = E @ A
        pos = tgt - cl @ Rn
        q = Gf.Matrix3d(*Rn.flatten().tolist()).ExtractRotation().GetQuaternion()
        im = q.GetImaginary(); poses[a] = [float(x) for x in pos] + [im[0], im[1], im[2], q.GetReal()]
        sh = [c["args"]["b"]["xy_ranges"] for c in tr["success"]["checks"] if c.get("comp_fixer2") and c["measure"] == "containment" and c["args"]["a"] == a][0]
        inside = sh[ax] <= loc[ax] <= sh[ax + 2]
        report.append(f"{a.split('/')[2]} row {loc[ax]:.4f} in [{sh[ax]:.4f},{sh[ax+2]:.4f}] {'OK' if inside else 'OVERFLOW'}")
    report.insert(len(report) - len(parts), f"-- {frame.split('/')[2]} comp centre {_} occupants {[(round(x[0],3), round(x[1],3)) for x in occ]}")
json.dump({"poses": poses, "joints": {}, "mechanisms": {}}, open(out, "w"), indent=1)
print("\n".join(report))
