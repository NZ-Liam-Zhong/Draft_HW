import sys, math
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1])
body = sys.argv[2]; hx, hy = float(sys.argv[3]), float(sys.argv[4]); R = float(sys.argv[5])
root = st.GetPrimAtPath(body)
for p in Usd.PrimRange(root):
    if not p.HasAPI(UsdPhysics.CollisionAPI): continue
    m = UsdGeom.Mesh(p)
    pts = m.GetPointsAttr().Get()
    if not pts: 
        print("noncmesh", p.GetPath()); continue
    xf = UsdGeom.Xformable(p).GetLocalTransformation()
    P = [xf.Transform(v) for v in pts]
    lo = [min(v[i] for v in P) for i in range(3)]; hi = [max(v[i] for v in P) for i in range(3)]
    dx = max(lo[0]-hx, 0, hx-hi[0]); dy = max(lo[1]-hy, 0, hy-hi[1])
    d = math.hypot(dx, dy)
    if d <= R:
        print(f"{p.GetName():28s} d={1000*d:5.1f}mm  x[{lo[0]:.4f},{hi[0]:.4f}] y[{lo[1]:.4f},{hi[1]:.4f}] ztop={hi[2]:.4f}")
