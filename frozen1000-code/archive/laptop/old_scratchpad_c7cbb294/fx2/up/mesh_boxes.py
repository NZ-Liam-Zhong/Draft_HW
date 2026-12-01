import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache(); p = st.GetPrimAtPath(sys.argv[2])
m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
# split into 8-vertex boxes if possible
k = int(sys.argv[3]) if len(sys.argv) > 3 else 8
for i in range(0, len(W), k):
    B = W[i:i + k]; print(i // k, B.min(0).round(4), B.max(0).round(4))
