"""f7c thin: film points vs rigid box colliders in a bundle's scene.usda (signed depth inside each OBB). usage: inbox_pts.py BUNDLE [film_glob] [box_glob]"""
import sys, fnmatch, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1] + "/scene.usda")
fg = sys.argv[2] if len(sys.argv) > 2 else "*"; bg = sys.argv[3] if len(sys.argv) > 3 else "*"
films, boxes = {}, {}
for p in st.Traverse():
    n = p.GetName()
    if str(p.GetPath()).startswith("/root/Deformables/") and p.IsA(UsdGeom.Mesh) and fnmatch.fnmatch(n, fg) and "PhysicsCollisionAPI" in [str(x) for x in p.GetAppliedSchemas()]:
        X = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
        P0 = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(), float); M = np.array(X); P = (np.c_[P0, np.ones(len(P0))] @ M)[:, :3]
        films[n] = P
    if p.IsA(UsdGeom.Cube) and fnmatch.fnmatch(n, bg) and "PhysicsCollisionAPI" in [str(s) for s in p.GetAppliedSchemas()]:
        X = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
        boxes[str(p.GetPath())] = np.array(X.GetInverse()), float(UsdGeom.Cube(p).GetSizeAttr().Get())/2
print("films", len(films), "boxes", len(boxes))
for fn, P in films.items():
    H = np.c_[P, np.ones(len(P))]
    for bp, (Minv, h) in boxes.items():
        L = (H @ Minv)[:, :3]  # USD row-vector convention -> local unit-cube coords (scale folded in)
        inside = np.all(np.abs(L) < h, axis=1)
        if inside.any():
            # depth in metres: need world-scale; approximate with local depth * scale from Minv
            S = 1.0 / np.linalg.norm(Minv[:3, :3], axis=0)
            d = (h - np.abs(L[inside])) * S
            print(f"{fn} in {bp.split('/')[-2]}: {inside.sum()} pts, depth max {1000*d.min(1).max():.2f} mm")
