# fixer1ak: parcel stack cross-section from an exported scene.usda: per existing_parcel the z of top/bottom layer near the
# footprint centre (|dx|,|dy| < 40 mm of its centroid), and payload centre z.  usage: f1ak_stack.py scene.usda
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache(0)
for p in st.Traverse():
    n = p.GetName()
    if n.startswith("existing_payload") and p.IsA(UsdGeom.Xformable) and p.GetParent().GetName() != n:
        M = np.array(xc.GetLocalToWorldTransform(p))
        if p.GetTypeName() in ("Xform", "Cube", "Mesh"): print("PAY", n, p.GetTypeName(), M[3, :3].round(4))
    if p.GetTypeName() == "Mesh" and n.startswith("existing_parcel"):
        pts = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); M = np.array(xc.GetLocalToWorldTransform(p))
        w = pts @ M[:3, :3] + M[3, :3]; c = w.mean(0)
        m = (abs(w[:, 0] - c[0]) < .04) & (abs(w[:, 1] - c[1]) < .04)
        z = np.sort(w[m, 2])
        if len(z) == 0: print("PAR", n, "no centre pts"); continue
        lo, hi = z[z < np.median(z)], z[z >= np.median(z)]
        print("PAR", n, "n", len(z), "bot", round(float(lo.mean()), 4), "top", round(float(hi.mean()), 4), "gap_mm", round(1000 * float(hi.mean() - lo.mean()), 1), "c", c.round(3))
