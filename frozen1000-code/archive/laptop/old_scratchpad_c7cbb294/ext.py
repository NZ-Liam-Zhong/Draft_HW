import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1] + "/scene.usda"); xc = UsdGeom.XformCache()
for path in sys.argv[2:]:
    P = []
    for q in Usd.PrimRange(st.GetPrimAtPath(path)):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            T = xc.GetLocalToWorldTransform(q); P += [list(T.Transform(x)) for x in UsdGeom.Mesh(q).GetPointsAttr().Get()]
    P = np.array(P); C = P - P.mean(0); w, V = np.linalg.eigh(np.cov(C.T)); pr = C @ V
    print(path, "pca extents", np.round(pr.max(0) - pr.min(0), 4).tolist(), "world bbox", np.round(P.min(0), 4).tolist(), np.round(P.max(0), 4).tolist(), "n", len(P))
