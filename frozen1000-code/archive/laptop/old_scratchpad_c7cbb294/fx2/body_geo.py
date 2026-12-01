"""body_geo.py USDA BODY [BODY...] : world pose, body-frame bbox of collision + visual meshes, and a top-height map of
collision geometry (world) for the first body. (fixer2)"""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
for bi, bp in enumerate(sys.argv[2:]):
    bl = st.GetPrimAtPath(bp); M = np.array(c.GetLocalToWorldTransform(bl))
    print("==", bp, "origin", M[3, :3].round(4), "R rows(local axes in world)", M[:3, :3].round(3).tolist())
    col, vis = [], []
    for p in Usd.PrimRange(bl):
        if p.IsA(UsdGeom.Mesh):
            P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
            (col if p.HasAPI(UsdPhysics.CollisionAPI) else vis).append(W)
        elif p.HasAPI(UsdPhysics.CollisionAPI) and p.IsA(UsdGeom.Cube):
            s = UsdGeom.Cube(p).GetSizeAttr().Get() / 2; corners = np.array([[x, y, z] for x in (-s, s) for y in (-s, s) for z in (-s, s)])
            col.append((np.c_[corners, np.ones(8)] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3])
    for nm, L in (("collision", col), ("visual", vis)):
        if not L: print(nm, "none"); continue
        W = np.vstack(L); B = (W - M[3, :3]) @ np.linalg.inv(M[:3, :3])
        print(nm, len(L), "pieces; world bbox", W.min(0).round(4), W.max(0).round(4), "body bbox", B.min(0).round(4), B.max(0).round(4))
    if bi == 0 and col:
        boxes = [(w.min(0), w.max(0)) for w in col]
        W = np.vstack(col); xs = np.linspace(W[:, 0].min(), W[:, 0].max(), 25); ys = np.linspace(W[:, 1].min(), W[:, 1].max(), 17)
        print("top-height map (mm above min z) of collision piece bboxes; rows y (low->high), cols x")
        z0 = W[:, 2].min()
        for y in ys:
            row = []
            for x in xs:
                h = [b[1][2] for b in boxes if b[0][0] <= x <= b[1][0] and b[0][1] <= y <= b[1][1]]
                row.append("%4d" % (1000 * (max(h) - z0)) if h else "   .")
            print("y %.3f" % y, "".join(row))
        print("x cols", " ".join("%.3f" % x for x in xs[::4]))
