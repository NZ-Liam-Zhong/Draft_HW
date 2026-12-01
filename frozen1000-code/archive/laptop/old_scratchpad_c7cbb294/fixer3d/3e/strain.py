# strain.py BUNDLE BAG GOAL_NPY [n_top] : edge strain of a goal shape vs the bag's rest shape and vs its start points
import numpy as np, sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1] + "/scene.usda"); p = st.GetPrimAtPath("/root/Deformables/" + sys.argv[2])
m = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)).T
P = np.array(p.GetAttribute("points").Get()); R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get())
S = np.linalg.norm(m[:3, :3], axis=0)  # scale
tri = np.array(p.GetAttribute("faceVertexIndices").Get()).reshape(-1, 3)
E = np.unique(np.sort(np.r_[tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [0, 2]]], axis=1), axis=0)
G = np.load(sys.argv[3]); n = int(sys.argv[4]) if len(sys.argv) > 4 else len(G) // 2
W = P @ m[:3, :3].T; RW = R @ m[:3, :3].T
L = lambda X: np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1)
lr, lp, lg = L(RW), L(W), L(G)
for nm, ref in (("rest", lr), ("start", lp)):
    s = lg / ref - 1
    print(f"{sys.argv[2]} vs {nm}: strain p5 {np.quantile(s,.05):+.3f} med {np.median(s):+.3f} p95 {np.quantile(s,.95):+.3f} max {s.max():+.3f} min {s.min():+.3f}")
s = lg / lr - 1; o = np.argsort(-s)[:6]
cross = (E[:, 0] < n) != (E[:, 1] < n)
print("  start vs rest strain med %+.3f p95 %+.3f | cross-layer edges %d strain(goal/rest) med %+.3f max %+.3f" % (np.median(lp / lr - 1), np.quantile(lp / lr - 1, .95), cross.sum(), np.median(s[cross]), s[cross].max()))
print("  worst edges", [(int(a), int(b), round(float(s[i]), 3)) for i, (a, b) in zip(o, E[o])])
print("  worst edge goal pts", np.round(G[E[o[0]]], 4).tolist())
