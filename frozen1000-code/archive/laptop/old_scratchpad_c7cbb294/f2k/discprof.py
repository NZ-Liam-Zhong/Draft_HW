import sys, json, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
# discprof.py SCENE ASSET LAX,LAY,LAZ : along-axis extent of the collision points per radial ring (body frame, axis = thin axis)
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache(); a = sys.argv[2]; la = np.array(json.loads("[" + sys.argv[3] + "]"), float); la /= np.linalg.norm(la)
p = st.GetPrimAtPath(f"/World/{a}/authored/base_link"); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p)))
for coll in (True, False):
    V = []
    for q in Usd.PrimRange(p):
        if not q.IsA(UsdGeom.Mesh): continue
        hc = q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False
        if hc != coll: continue
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    if not V: continue
    V = np.vstack(V); c = V.mean(0); h = (V - c) @ la; r = np.linalg.norm((V - c) - np.outer(h, la), axis=1)
    print("collision" if coll else "visual", len(V), "centre(body)", c.round(4), "h range", h.min().round(4), h.max().round(4), "rmax", r.max().round(4))
    for r0 in np.arange(0, r.max() + 0.004, 0.004):
        s = (r >= r0) & (r < r0 + 0.004)
        if s.any(): print("  r %.3f h %.4f..%.4f n %d" % (r0, h[s].min(), h[s].max(), s.sum()))
