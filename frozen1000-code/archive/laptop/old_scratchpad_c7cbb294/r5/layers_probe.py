import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1] + "/scene.usda")
for p in st.GetPrimAtPath("/root/Deformables").GetChildren():
    if not p.IsA(UsdGeom.Mesh): continue
    R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get() or [], float)
    P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(), float)
    if not len(R): continue
    c = R - R.mean(0); w, v = np.linalg.eigh(c.T @ c); n = v[:, 0]
    h = c @ n
    print(p.GetName(), len(R), "normal", np.round(n, 3), "rest h uniq", np.unique(np.round(h, 4))[:8], "ext", np.round(R.max(0) - R.min(0), 4),
          "start-rest maxdev", round(float(np.abs(P - R).max()), 4))
