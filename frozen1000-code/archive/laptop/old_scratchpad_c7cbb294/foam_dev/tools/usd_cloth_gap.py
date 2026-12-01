"""usd_cloth_gap.py <scene.usda> <surface prim name> [prefix]: for each TetMesh (prefix), the surface deformable's
vertices under its footprint: (pad bottom z) - (cloth z) min/median, and both restOffsets."""
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); cname = sys.argv[2]; pre = sys.argv[3] if len(sys.argv) > 3 else ""
cloth = None
for p in st.Traverse():
    if p.GetName() == cname and p.GetTypeName() == "Mesh":
        cloth = p
cp = np.asarray(UsdGeom.Mesh(cloth).GetPointsAttr().Get(), float)
print(cname, "restOffset", cloth.GetAttribute("physxCollision:restOffset").Get(), "n", len(cp))
from scipy.spatial import cKDTree
for p in st.Traverse():
    if p.GetTypeName() != "TetMesh" or not p.GetName().startswith(pre): continue
    pts = np.asarray(UsdGeom.TetMesh(p).GetPointsAttr().Get(), float)
    lo = pts[:, 2] <= pts[:, 2].min() + 1e-3
    tree = cKDTree(cp[:, :2])
    d, i = tree.query(pts[lo][:, :2], k=1)
    gap = pts[lo][:, 2] - cp[i, 2]
    print(f"{p.GetName():24s} rest {p.GetAttribute('physxCollision:restOffset').Get()*1e3:.3f} mm  bottom-cloth gap min {gap.min()*1e3:.3f} med {np.median(gap)*1e3:.3f} mm (xy nn {d.max()*1e3:.1f} mm)")
