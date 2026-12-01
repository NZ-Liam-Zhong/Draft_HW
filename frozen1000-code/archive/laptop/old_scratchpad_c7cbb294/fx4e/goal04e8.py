# fixer4e: goal for 04e8f42b: both tag batches stacked on sorted_tag_stack (deformable xform poses, points in world)
import json, math, sys
import numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); out = sys.argv[2]; gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0012
def pts(n):
    p = [x for x in st.Traverse() if x.GetName() == n and x.IsA(UsdGeom.Mesh)][0]
    M = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)).T
    P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); P = (M[:3, :3] @ P.T).T + M[:3, 3]
    return P
S = pts("sorted_tag_stack"); top = S[:, 2].max(); cxy = (S[:, :2].min(0) + S[:, :2].max(0)) / 2
print("stack top", top, "centre", cxy)
z = top + gap; goal = {"poses": {}, "joints": {}, "mechanisms": {}}
for n in ("tag_batch_2", "tag_batch_1"):
    P = pts(n); c = P.mean(0); best = None
    for d in np.arange(-90, 90, 0.5):
        t = math.radians(d); R = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
        Q = (R @ (P - c).T).T; w = np.ptp(Q[:, 0]); h = np.ptp(Q[:, 1])
        if h < 0.110 and (best is None or w < best[0]): best = (w, d, R, Q)
    w, d, R, Q = best
    mid = (Q[:, :2].min(0) + Q[:, :2].max(0)) / 2
    tgt = np.array([cxy[0] - mid[0], cxy[1] - mid[1], z - Q[:, 2].min()])  # new centroid
    tr = tgt - R @ c; h = math.radians(d) / 2
    goal["poses"][n] = [float(x) for x in tr] + [0.0, 0.0, math.sin(h), math.cos(h)]
    print(n, "yaw", d, "w", round(w, 4), "h", round(float(np.ptp(Q[:, 1])), 4), "z", round(z, 4), "thick", round(float(np.ptp(Q[:, 2])), 4))
    z = z + float(np.ptp(Q[:, 2])) + gap
json.dump(goal, open(out, "w"), indent=1)
