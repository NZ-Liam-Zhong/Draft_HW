import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
# wallslice.py SCENE ASSET x0 x1 z0 z1 : inner +-y walls of a compartment (body frame), from collision triangles sampled densely
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache(); a = sys.argv[2]
x0, x1, z0, z1 = map(float, sys.argv[3:7])
p = st.GetPrimAtPath(f"/World/{a}/authored/base_link"); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p)))
S = []; rng = np.random.default_rng(0)
for q in Usd.PrimRange(p):
    if not q.IsA(UsdGeom.Mesh) or not q.HasAPI(UsdPhysics.CollisionAPI): continue
    if UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is False: continue
    m = UsdGeom.Mesh(q); P = np.array(m.GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3]
    c = np.array(m.GetFaceVertexCountsAttr().Get()); idx = np.array(m.GetFaceVertexIndicesAttr().Get()); o = 0
    T = []
    for n in c:
        f = idx[o:o + n]; o += n
        for k in range(1, n - 1): T.append((f[0], f[k], f[k + 1]))
    for t in T:
        poly = [L[t[0]], L[t[1]], L[t[2]]]
        for ax, val, keep in ((0, x0, 1), (0, x1, -1), (2, z0, 1), (2, z1, -1)):
            out = []
            for k in range(len(poly)):
                P1, P2 = poly[k], poly[(k + 1) % len(poly)]
                d1, d2 = keep * (P1[ax] - val), keep * (P2[ax] - val)
                if d1 >= 0: out.append(P1)
                if (d1 >= 0) != (d2 >= 0): out.append(P1 + (P2 - P1) * (d1 / (d1 - d2)))
            poly = out
            if not poly: break
        if poly: S.extend(poly)
S = np.array(S)
q = S[(S[:, 0] > x0) & (S[:, 0] < x1) & (S[:, 2] >= z0) & (S[:, 2] <= z1)]
neg = q[q[:, 1] < -0.02]; pos = q[q[:, 1] > 0.02]
print(a, "x", x0, x1, "z", z0, z1, "-y wall (max y of y<-0.02):", neg[:, 1].max().round(4) if len(neg) else None,
      "+y wall (min y of y>0.02):", pos[:, 1].min().round(4) if len(pos) else None, "n", len(q))
