# lean.py STAGED : thin-axis tilt (|axis.z| and lean-from-vertical-edge deg) of every rigid body's mesh (PCA), marks kinematic ones (fixer2c)
import sys, json, math
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1] + "/scene.usda"); xc = UsdGeom.XformCache()
for p in st.Traverse():
    if not p.HasAPI(UsdPhysics.RigidBodyAPI): continue
    rb = UsdPhysics.RigidBodyAPI(p); kin = rb.GetKinematicEnabledAttr().Get(); en = rb.GetRigidBodyEnabledAttr().Get()
    pts = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh):
            T = xc.GetLocalToWorldTransform(q); v = q.GetAttribute("points").Get()
            if v: pts += [list(T.Transform(x)) for x in v[:: max(1, len(v) // 3000)]]
    if len(pts) < 10: continue
    P = np.array(pts); P -= P.mean(0); w, V = np.linalg.eigh(np.cov(P.T)); ax = V[:, 0]; ext = np.sqrt(w) * 2
    if ext[0] / max(ext[1], 1e-9) > 0.6: continue   # not disc-like
    print(str(p.GetPath())[:45], "kin" if kin else ("static" if en is False else "dyn"), "|thin.z|=%.3f lean=%.1fdeg" % (abs(ax[2]), math.degrees(math.asin(min(1, abs(ax[2]))))), "ext", np.round(ext, 3).tolist())
