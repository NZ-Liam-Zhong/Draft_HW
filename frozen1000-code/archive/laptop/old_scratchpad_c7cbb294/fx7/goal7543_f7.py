"""goal7543.py [ANGLE_DEG]: raw_7543ceeac700 opened-carton goal SHAPE (deformable_points) from the exported stage.
The carton's four roof flaps are found as the connected components of the roof vertices once the wall-top (hinge) rows
are removed; each flap is turned rigidly about its own hinge line (the wall-top edge it meets) outward by ANGLE_DEG
(default 110: 20 deg past vertical). A rigid turn about the crease is an isometry: no stretch, the rest shape is unchanged
(the goal is a deformed configuration of the same mesh). Writes goal_open/goal_open.json (rigid poses from goal_l1.json)."""
import json, os, sys, math, numpy as np
from collections import defaultdict
from pxr import Usd, UsdGeom
D = os.path.expanduser(os.environ["G7543_D"]); B = D + "/staged/isaac"; out = D + "/" + os.environ.get("G7543_OUT", "goal_open"); os.makedirs(out, exist_ok=True)
ANG = math.radians(float(sys.argv[1]) if len(sys.argv) > 1 else 110.0)
st = Usd.Stage.Open(B + "/scene.usda"); p = st.GetPrimAtPath("/root/Deformables/cardboard_box"); mesh = UsdGeom.Mesh(p)
M = np.array(UsdGeom.XformCache().GetLocalToWorldTransform(p)).T
P = np.array(mesh.GetPointsAttr().Get(), float); W = (M[:3, :3] @ P.T).T + M[:3, 3]
R0 = np.array(p.GetAttribute("omniphysics:restShapePoints").Get(), float)  # rest = the authored closed carton
tri = np.array(p.GetAttribute("omniphysics:restTriVtxIndices").Get(), int)
assert len(R0) == len(W), (len(R0), len(W))
# carton frame from the rest shape: x half .15, y half .20, z 0..0.25 above the floor at z0
lo, hi = R0.min(0), R0.max(0); cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; z0 = lo[2]; ztop = z0 + 0.25
X, Y = 0.15, 0.20; E = 1e-4
loc = R0 - np.array([cx, cy, z0])
roof = loc[:, 2] > 0.2435
adj = defaultdict(set)
for a, b, c in tri:
    for u, v in ((a, b), (b, c), (c, a)): adj[u].add(v); adj[v].add(u)
# hinge = the wall-top rows: roof vertices joined by an edge to a wall vertex below the roof
hinge = np.array([bool(roof[i]) and any(not roof[j] for j in adj[i]) for i in range(len(R0))])
free = set(np.where(roof & ~hinge)[0].tolist()); comps = []
while free:
    s = free.pop(); stack = [s]; comp = {s}
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v in free: free.remove(v); comp.add(v); stack.append(v)
    comps.append(np.array(sorted(comp)))
comps = [c for c in comps if len(c) > 20]
print("flap components", [len(c) for c in comps], "exported vs rest max mm", round(float(np.abs(W - R0).max()) * 1000, 2))
assert len(comps) == 4, "expected 4 flaps"
G = W.copy(); report = {}
for c in comps:
    h = [v for v in set().union(*[adj[i] for i in c]) if hinge[v]]
    H = loc[h]; C = loc[c]; m_ = C.mean(0)
    print("comp", len(c), "local lo", np.round(C.min(0), 4), "hi", np.round(C.max(0), 4), "hinge pts", len(h))
    if abs(m_[0]) / X > abs(m_[1]) / Y:  # left/right flap: hinge along y at x = +-X
        sx = np.sign(m_[0]); side = "left" if sx < 0 else "right"; axis = np.array([0, 1.0, 0]); out_dir = np.array([sx, 0, 0])
        piv_l = np.array([sx * X, 0.0, 0.25])
    else:
        sy = np.sign(m_[1]); side = "front" if sy < 0 else "back"; axis = np.array([1.0, 0, 0]); out_dir = np.array([0, sy, 0])
        piv_l = np.array([0.0, sy * Y, 0.25])
    # turn the EXPORTED flap points about the EXPORTED hinge row (a line fit through it): the edges keep their exported
    # lengths (the hinge row itself does not move)
    Hw = W[h]; piv = Hw.mean(0); ax_ = np.linalg.svd(Hw - piv)[2][0]; ax_ /= np.linalg.norm(ax_)
    inward = W[c].mean(0) - piv; inward -= ax_ * (ax_ @ inward); inward /= np.linalg.norm(inward)
    def rot(v, k):
        return v * math.cos(ANG) + np.cross(k, v) * math.sin(ANG) + k * (k @ v) * (1 - math.cos(ANG))
    k_ = ax_ if rot(inward, ax_)[2] > 0 else -ax_  # up and over (not down into the carton)
    v_w = W[c] - piv; G[c] = np.array([rot(v, k_) for v in v_w]) + piv; v_l = v_w
    tip = G[c][np.argmax(np.linalg.norm(v_l, axis=1))]
    report[side] = {"n": int(len(c)), "hinge_pts": len(h), "hinge_fit_mm": round(float(np.abs((Hw - piv) - np.outer((Hw - piv) @ ax_, ax_)).max()) * 1000, 2), "turn_deg": round(math.degrees(ANG), 1), "tip_world": np.round(tip, 4).tolist()}
# no-stretch check: edge lengths of the goal vs the rest shape
e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); rl = np.linalg.norm(R0[e[:, 0]] - R0[e[:, 1]], axis=1)
gl = np.linalg.norm(G[e[:, 0]] - G[e[:, 1]], axis=1); ratio = gl / np.maximum(rl, 1e-9)
print(json.dumps(report)); print("edge ratio vs rest: min %.4f p99 %.4f max %.4f" % (ratio.min(), np.percentile(ratio, 99), ratio.max()))
wr = np.linalg.norm(W[e[:, 0]] - W[e[:, 1]], axis=1) / np.maximum(rl, 1e-9); print("exported start edge ratio vs rest: min %.4f p99 %.4f max %.4f" % (wr.min(), np.percentile(wr, 99), wr.max()))
print("goal vs exported start edge ratio max dev %.2e" % np.abs(gl / np.maximum(np.linalg.norm(W[e[:, 0]] - W[e[:, 1]], axis=1), 1e-12) - 1).max())
G_local = (np.linalg.inv(M[:3, :3]) @ (G - M[:3, 3]).T).T
np.save(out + "/cardboard_box_points.npy", G.astype(np.float32))
g = json.load(open(D + "/goal_l1.json")); g.setdefault("deformable_points", {})
g["deformable_points"]["cardboard_box"] = {"file": "cardboard_box_points.npy", "frame": "world", "n": int(len(G)),
    "source": f"opened carton (fixer 1s 2026-11-13): the exported carton's 4 roof flaps (connected roof components without the wall-top hinge rows) "
              f"each turned rigidly {math.degrees(ANG):.0f} deg outward about its own wall-top hinge line; isometric (edge ratio vs rest max {ratio.max():.4f}); "
              "rest shape unchanged"}
json.dump(g, open(out + "/goal_open.json", "w"), indent=1); json.dump({"flaps": report, "edge_ratio": [float(ratio.min()), float(np.percentile(ratio, 99)), float(ratio.max())]}, open(out + "/shape.json", "w"), indent=1)
print("written", out + "/goal_open.json")
if os.environ.get("DBG"):
    lab = np.full(len(G), -1)
    for i, c in enumerate(comps): lab[c] = i
    for j in np.argsort(-ratio)[:12]:
        a, b = e[j]; print("edge", round(float(ratio[j]), 2), "rest mm", round(float(rl[j]) * 1000, 2), [int(lab[a]), bool(hinge[a]), np.round(loc[a], 4).tolist()], [int(lab[b]), bool(hinge[b]), np.round(loc[b], 4).tolist()])
