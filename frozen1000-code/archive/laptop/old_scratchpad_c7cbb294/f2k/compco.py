import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
# compco.py SCENE BIN ANG_DEG WALLY WALLZ x0 x1 ASSET... : points of ASSETs (collision) in compartment coords: s along u=(0,cos,sin) from the -y wall plane, t along w=(0,-sin,cos)
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(f"/World/{sys.argv[2]}/authored/base_link")))
a = np.radians(float(sys.argv[3])); u = np.array([0, np.cos(a), np.sin(a)]); w = np.array([0, -np.sin(a), np.cos(a)])
ref = np.array([0, float(sys.argv[4]), float(sys.argv[5])]); x0, x1 = float(sys.argv[6]), float(sys.argv[7])
for A in sys.argv[8:]:
    p = st.GetPrimAtPath(f"/World/{A}/authored/base_link"); V = []
    for q in Usd.PrimRange(p):
        if not q.IsA(UsdGeom.Mesh) or not q.HasAPI(UsdPhysics.CollisionAPI): continue
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ np.linalg.inv(Mb)))[:, :3])
    V = np.vstack(V); V = V[(V[:, 0] > x0) & (V[:, 0] < x1)]
    s = (V - ref) @ u; t = (V - ref) @ w
    print(A, len(V))
    for s0 in np.arange(np.floor(s.min() / 0.004) * 0.004, s.max(), 0.004):
        k = (s >= s0) & (s < s0 + 0.004)
        if k.any(): print("  s %.3f t %.4f..%.4f n %d" % (s0, t[k].min(), t[k].max(), k.sum()))
