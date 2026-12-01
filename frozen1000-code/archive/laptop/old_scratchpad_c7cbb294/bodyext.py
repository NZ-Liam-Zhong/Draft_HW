"""bodyext.py SCENE BODY... : collision-point extents in each body's own frame + world axis of body x/y/z (fixer2d)"""
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
for b in sys.argv[2:]:
    bp = st.GetPrimAtPath(b); Bw = np.array(c.GetLocalToWorldTransform(bp)); Binv = np.linalg.inv(Bw)
    pts = []
    for p in Usd.PrimRange(bp):
        if p.IsA(UsdGeom.Mesh) and "collision" in str(p.GetPath()).lower() or (p.IsA(UsdGeom.Mesh) and p.GetAttribute("physics:collisionEnabled")):
            P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); M = np.array(c.GetLocalToWorldTransform(p)) @ Binv
            pts.append((np.c_[P, np.ones(len(P))] @ M)[:, :3])
    if not pts: print(b, "no colliders"); continue
    P = np.vstack(pts); R = Bw[:3, :3]; sc = np.linalg.norm(R, axis=1)
    print(b, "min", P.min(0).round(4), "max", P.max(0).round(4), "origin", Bw[3, :3].round(4), "bx", (R[0]/sc[0]).round(3), "by", (R[1]/sc[1]).round(3), "bz", (R[2]/sc[2]).round(3))
