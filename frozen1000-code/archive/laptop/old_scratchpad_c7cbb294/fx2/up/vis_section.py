import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache(); bl = st.GetPrimAtPath(sys.argv[2])
for z in [float(v) for v in sys.argv[3].split(",")]:
    segs = []
    for p in Usd.PrimRange(bl):
        if not p.IsA(UsdGeom.Mesh) or p.HasAPI(UsdPhysics.CollisionAPI): continue
        m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
        cnt = m.GetFaceVertexCountsAttr().Get(); idx = m.GetFaceVertexIndicesAttr().Get(); k = 0
        for cc in cnt:
            for j in range(1, cc - 1):
                t = W[[idx[k], idx[k + j], idx[k + j + 1]]]; d = t[:, 2] - z
                pts = []
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    if d[a] * d[b] < 0: pts.append(t[a] + (t[b] - t[a]) * d[a] / (d[a] - d[b]))
                if len(pts) == 2: segs.append(pts)
            k += cc
    S = np.array([q for s in segs for q in s])
    print("z=%.3f n=%d" % (z, len(segs)))
    for y in np.arange(S[:, 1].min(), S[:, 1].max() + 1e-9, 0.008):
        sel = S[np.abs(S[:, 1] - y) < 0.002]
        if len(sel): print("  y %.3f  x crossings %s" % (y, sorted(set(np.round(sel[:, 0], 3)))[:12]))
