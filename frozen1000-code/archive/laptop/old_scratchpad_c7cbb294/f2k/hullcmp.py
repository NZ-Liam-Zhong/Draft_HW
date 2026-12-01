import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
for a in sys.argv[2:]:
    p = st.GetPrimAtPath(f"/World/{a}/authored/base_link"); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p)))
    S = {True: [], False: []}; vis = []
    for q in Usd.PrimRange(p):
        if not q.IsA(UsdGeom.Mesh): continue
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3]
        if q.HasAPI(UsdPhysics.CollisionAPI):
            en = UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get(); S[en is not False].append(L)
        else: vis.append(L)
    for k, lab in ((True, "enabled"), (False, "disabled")):
        if not S[k]: print(a, lab, "none"); continue
        V = np.vstack(S[k]); ev, E = np.linalg.eigh(np.cov((V - V.mean(0)).T))
        print(a, lab, len(S[k]), "centre", V.mean(0).round(4), "min", V.min(0).round(4), "max", V.max(0).round(4), "thin", E[:, 0].round(3))
    if vis:
        V = np.vstack(vis); print(a, "visual centre", V.mean(0).round(4), "min", V.min(0).round(4), "max", V.max(0).round(4))
