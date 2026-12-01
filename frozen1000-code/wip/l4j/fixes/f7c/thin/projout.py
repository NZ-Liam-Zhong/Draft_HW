"""f7c thin DIAG: push film points that start inside rigid box colliders out through the nearest face (+CLEAR m). usage: projout.py SRC_BUNDLE DST_BUNDLE film_glob box_glob [CLEAR]"""
import sys, fnmatch, shutil, numpy as np
from pxr import Usd, UsdGeom, Vt, Gf
src, dst, fg, bg = sys.argv[1:5]; clear = float(sys.argv[5]) if len(sys.argv) > 5 else 6e-4
shutil.copytree(src, dst, symlinks=True)
st = Usd.Stage.Open(dst + "/scene.usda")
boxes = []
for p in st.Traverse():
    if p.IsA(UsdGeom.Cube) and fnmatch.fnmatch(p.GetName(), bg) and "PhysicsCollisionAPI" in [str(s) for s in p.GetAppliedSchemas()]:
        M = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); h = float(UsdGeom.Cube(p).GetSizeAttr().Get()) / 2
        S = np.linalg.norm(M[:3, :3], axis=1)  # row-vector: rows = scaled local axes
        R = M[:3, :3] / S[:, None]; c = M[3, :3]
        boxes.append((p.GetName(), R, c, S * h))
tot = 0
for p in st.Traverse():
    if not (str(p.GetPath()).startswith("/root/Deformables/") and p.IsA(UsdGeom.Mesh) and fnmatch.fnmatch(p.GetName(), fg)
            and "PhysicsCollisionAPI" in [str(s) for s in p.GetAppliedSchemas()]):
        continue
    M = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); Mi = np.linalg.inv(M)
    P0 = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(), float); P = (np.c_[P0, np.ones(len(P0))] @ M)[:, :3]
    moved = 0
    for _ in range(4):
        any_in = False
        for name, R, c, he in boxes:
            L = (P - c) @ R.T
            pen = he - np.abs(L); inside = np.all(pen > 0, axis=1)
            if not inside.any():
                continue
            any_in = True
            for i in np.where(inside)[0]:
                a = int(np.argmin(pen[i])); L[i, a] = np.sign(L[i, a] or 1.0) * (he[a] + clear); moved += 1
            P = L @ R + c
        if not any_in:
            break
    if moved:
        tot += moved
        Pl = (np.c_[P, np.ones(len(P))] @ Mi)[:, :3]
        UsdGeom.Mesh(p).GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, v)) for v in Pl]))
        print("moved", p.GetName(), moved)
st.GetRootLayer().Save(); print("total", tot)
