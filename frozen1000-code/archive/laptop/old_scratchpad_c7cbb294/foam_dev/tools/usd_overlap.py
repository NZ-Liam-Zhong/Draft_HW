"""usd_overlap.py <scene.usda>: soft-soft (TetMesh) interpenetration and clearance at t=0 of an exported stage,
plus restOffsets. Uses dev_exp soft_inset's measures."""
import sys, numpy as np
sys.path.insert(0, "/home/rss/rss/dev/foam/dev_exp")
from rss_isaac_export.soft_inset import inset_overlaps, clearances
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
bodies, ro = {}, {}
for p in st.Traverse():
    if p.GetTypeName() != "TetMesh": continue
    tm = UsdGeom.TetMesh(p)
    pts = np.asarray(tm.GetPointsAttr().Get(), float)
    tets = np.asarray(tm.GetTetVertexIndicesAttr().Get(), np.int64).reshape(-1, 4)
    bodies[p.GetName()] = (pts, tets)
    ro[p.GetName()] = p.GetAttribute("physxCollision:restOffset").Get()
_, _, rep = inset_overlaps(bodies, 0.0)
cl = clearances(bodies)
near = {k: v for k, v in cl.items() if np.isfinite(v)}
print(f"volume bodies {len(bodies)}; overlapping pairs {rep['pairs']}, deepest {rep['max_overlap_m']*1e3:.4f} mm, bodies {len(rep['bodies'])}; "
      f"bodies within 1.5 mm of another {len(near)}, min clearance {min(near.values(), default=float('nan'))*1e3:.4f} mm; "
      f"restOffset range {min(ro.values())*1e3:.4f}-{max(ro.values())*1e3:.4f} mm")
