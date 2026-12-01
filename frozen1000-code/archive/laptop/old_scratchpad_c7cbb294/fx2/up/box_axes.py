"""box_axes.py USDA BODY... : principal axes of each body's collision mesh in its body frame (box-like parts)."""
import sys, json, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache(); out = {}
for bp in sys.argv[2:]:
    bl = st.GetPrimAtPath(bp); M = np.array(c.GetLocalToWorldTransform(bl))
    P = []
    for p in Usd.PrimRange(bl):
        if p.IsA(UsdGeom.Mesh) and p.HasAPI(UsdPhysics.CollisionAPI):
            V = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[V, np.ones(len(V))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
            P.append((W - M[3, :3]) @ np.linalg.inv(M[:3, :3]))
    B = np.vstack(P); ctr = (B.min(0) + B.max(0)) / 2
    # brute-force the box: rotations about each axis pair minimising bbox volume
    best = None
    from scipy.spatial.transform import Rotation as R
    for rx in np.radians(np.arange(-45, 46, 3)):
        for ry in np.radians(np.arange(-45, 46, 3)):
            for rz in np.radians(np.arange(-45, 46, 1)):
                Q = R.from_euler("xyz", [rx, ry, rz]).as_matrix(); X = (B - ctr) @ Q
                vol = np.prod(X.max(0) - X.min(0))
                if best is None or vol < best[0]: best = (vol, (rx, ry, rz), Q, X)
    vol, ang, Q, X = best
    half = (X.max(0) - X.min(0)) / 2; cc = ctr + Q @ ((X.max(0) + X.min(0)) / 2)
    out[bp.split("/")[-2].replace("asset_", "")] = {"R_body_from_box": Q.tolist(), "half": half.round(4).tolist(), "centre_body": cc.round(4).tolist(), "euler_deg": np.degrees(ang).round(1).tolist()}
    print(bp, "half", half.round(4), "euler", np.degrees(ang).round(1), "centre", cc.round(4))
json.dump(out, open("box_axes.json", "w"), indent=1)
