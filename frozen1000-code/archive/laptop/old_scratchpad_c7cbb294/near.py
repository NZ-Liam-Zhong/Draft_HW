"""Which rod capsules are near/inside each deformable (by its points) at t=0. usage: near.py scene.usda [names...]"""
import sys, collections
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); cache = UsdGeom.XformCache(0)
want = sys.argv[2:]
caps = []
for p in st.Traverse():
    if p.IsA(UsdGeom.Capsule) and p.HasAPI(UsdPhysics.CollisionAPI) and p.GetParent().GetParent().GetCustomDataByKey("rss:rod_chain"):
        c = UsdGeom.Capsule(p); h = c.GetHeightAttr().Get(); r = c.GetRadiusAttr().Get()
        M = np.array(cache.GetLocalToWorldTransform(p)).T
        caps.append((str(p.GetParent().GetPath()), (M @ [0, 0, -h / 2, 1])[:3], (M @ [0, 0, h / 2, 1])[:3], r))
for p in st.Traverse():
    listed = p.GetMetadata("apiSchemas")
    if not listed or "OmniPhysicsDeformableBodyAPI" not in list(listed.GetAddedOrExplicitItems()): continue
    name = str(p.GetPath()).split("/")[-1]
    if want and name not in want: continue
    pts = np.array(p.GetAttribute("points").Get(), float)
    M = np.array(cache.GetLocalToWorldTransform(p)).T; pts = pts @ M[:3, :3].T + M[:3, 3]
    ro = p.GetAttribute("physxCollision:restOffset").Get(); co = p.GetAttribute("physxCollision:contactOffset").Get()
    lo, hi = pts.min(0), pts.max(0)
    best = []
    for path, a, b, r in caps:
        d = b - a; t = np.clip(((pts - a) @ d) / max(d @ d, 1e-12), 0, 1)
        dist = np.linalg.norm(pts - (a + t[:, None] * d), axis=1) - r
        best.append((dist.min(), path, int((dist < 0).sum())))
    best.sort()
    print(name, "z[%.4f,%.4f]" % (lo[2], hi[2]), "restOff", ro, "contactOff", co, "nearest caps:", [(round(x * 1e3, 2), q.split('/')[-2] + '/' + q.split('/')[-1], n) for x, q, n in best[:4]])
