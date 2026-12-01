"""pile.py SCENE : asset_0009 structure; per connected component: bin-body centroid, floor gap (min m.p+0.0333), thin axis"""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
O = np.array([0.0119, -0.175, 0.517]); m = np.array([0.001, -0.1392, 0.9902]); m /= np.linalg.norm(m)
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u)
root = st.GetPrimAtPath("/World/asset_0009")
for q in Usd.PrimRange(root):
    t = q.GetTypeName(); api = [a for a in q.GetAppliedSchemas()]
    if t in ("Xform", "Scope") or q.HasAPI(UsdPhysics.RigidBodyAPI): print("PRIM", q.GetPath(), t, api)
    if not q.IsA(UsdGeom.Mesh): continue
    hc = q.HasAPI(UsdPhysics.CollisionAPI)
    me = UsdGeom.Mesh(q); P = np.array(me.GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(xc.GetLocalToWorldTransform(q)))[:, :3] - O
    idx = np.array(me.GetFaceVertexIndicesAttr().Get()); cnt = np.array(me.GetFaceVertexCountsAttr().Get())
    # union-find components
    par = np.arange(len(P))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    o = 0
    for n in cnt:
        r0 = f(idx[o])
        for k in idx[o+1:o+n]:
            rk = f(k)
            if rk != r0: par[rk] = r0
        o += n
    roots = np.array([f(i) for i in range(len(P))]); comps = np.unique(roots)
    print("MESH", q.GetPath(), "coll", hc, "pts", len(P), "comps", len(comps))
    rows = []
    for c in comps:
        V = W[roots == c]
        if len(V) < 20: continue
        cc = V.mean(0); X = V - cc; ev, evec = np.linalg.eigh(X.T @ X); ax = evec[:, 0]
        th = np.ptp(X @ ax); gap = (V @ m).min() + 0.0333
        rows.append((cc[0], cc, gap, ax, th, len(V), (V @ u).min() + 0.0502, (V @ m).max() + 0.0333))
    for r in sorted(rows, key=lambda r: (round(r[1][0], 2), r[1][1])):
        print("  c(body) %s floorgap %.4f top %.4f s_min(from -y wall) %.4f thin_axis %s thick %.4f n %d" % (r[1].round(4), r[2], r[7], r[6], r[3].round(3), r[4], r[5]))
