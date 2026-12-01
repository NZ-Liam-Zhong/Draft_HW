"""fixer4b 2026-11-13: GX011151 goal = the L1 agent's goal (7/8, ref/doability/goal.json) + a U-folded SHAPE for pink_tube
(deformable goal-shape precedent; the tube's rest shape is unchanged, no stretch of its centreline).
U in the carton frame: legs along the tray's side flanges (x = +-XL), bend (centreline radius RB) at the closed -y end,
centred YC; centreline ZC over the flange top. Each tube point keeps its arc-length s along its rest centreline and its
cross-section offset (u horizontal-normal, w vertical) -> C(s) + u N(s) + w Z.
    python g151_utube.py OUTDIR [XL RB YC ZC]"""
import json, sys, numpy as np
from pxr import Usd, UsdGeom
from scipy.spatial.transform import Rotation as R
out = sys.argv[1]
XL, RB, YC, ZC = (float(x) for x in (sys.argv[2:6] if len(sys.argv) > 5 else (0.049, 0.049, -0.088, 0.0525)))
st = Usd.Stage.Open("nas/isaac/scene.usda"); xc = UsdGeom.XformCache()
p = st.GetPrimAtPath("/root/Deformables/pink_tube"); v = np.array(p.GetAttribute("points").Get(), float)
M = np.array(xc.GetLocalToWorldTransform(p)).T; W = v @ M[:3, :3].T + M[:3, 3]
# rest centreline: along the long axis (y), binned mean of x,z
y = W[:, 1]; nb = 60; edges = np.linspace(y.min(), y.max(), nb + 1); mid = (edges[:-1] + edges[1:]) / 2
cx = np.array([W[(y >= edges[i]) & (y <= edges[i + 1]), 0].mean() for i in range(nb)])
cz = np.array([W[(y >= edges[i]) & (y <= edges[i + 1]), 2].mean() for i in range(nb)])
cxs, czs = np.interp(y, mid, cx), np.interp(y, mid, cz)
seg = np.sqrt(np.diff(mid) ** 2 + np.diff(cx) ** 2 + np.diff(cz) ** 2); sm = np.concatenate([[0], np.cumsum(seg)])
L = sm[-1] + (mid[0] - y.min()) + (y.max() - mid[-1])
s = np.interp(y, mid, sm) + (mid[0] - y.min())
# local frame of the rest centreline: tangent ~ +y (with the bow), u = horizontal normal, w = z
tx = np.gradient(cx, mid); tx_s = np.interp(y, mid, tx)
u = (W[:, 0] - cxs) / np.sqrt(1 + tx_s ** 2); w = W[:, 2] - czs
leg = (L - np.pi * RB) / 2
def C(sv):
    """centreline and its horizontal left-normal at arc length sv: leg 1 at x=+XL from y=YC+leg down to YC, the bend
    round (0, YC) through the -y apex, leg 2 at x=-XL back up to YC+leg"""
    P = np.zeros((len(sv), 3)); N = np.zeros((len(sv), 3))
    a = sv < leg; b = (sv >= leg) & (sv <= leg + np.pi * RB); c = sv > leg + np.pi * RB
    P[a] = np.c_[np.full(a.sum(), XL), YC + leg - sv[a], np.zeros(a.sum())]; N[a] = [1, 0, 0]
    th = (sv[b] - leg) / RB
    P[b] = np.c_[RB * np.cos(th), YC - RB * np.sin(th), np.zeros(b.sum())]; N[b] = np.c_[np.cos(th), -np.sin(th), 0 * th]
    sc = sv[c] - leg - np.pi * RB
    P[c] = np.c_[np.full(c.sum(), -XL), YC + sc, np.zeros(c.sum())]; N[c] = [-1, 0, 0]
    return P, -N   # N = t x z (right-hand normal, as +x is for the rest tube's +y tangent): no mirroring
Pc, Nc = C(s)
Lc = Pc + u[:, None] * Nc + np.c_[np.zeros(len(s)), np.zeros(len(s)), ZC + w]
g = json.load(open("ref/doability/goal.json"))
cb = g["poses"]["cardboard_box"]; Rc = R.from_quat(cb[3:7]).as_matrix(); pc = np.array(cb[:3])
Wg = Lc @ Rc.T + pc
np.save(f"{out}/pink_tube_points.npy", Wg.astype(np.float32))
g["deformable_points"] = {"pink_tube": {"file": "pink_tube_points.npy", "frame": "world", "n": int(len(Wg)),
    "source": f"fixer4b g151_utube.py: U fold, legs x=+-{XL} on the tray flanges, bend R={RB} centred y={YC} (closed end), "
              f"centreline z={ZC} in the carton frame; arc length kept (L={L:.4f})"}}
g["_note"] = "fixer4b: L1 agent goal (unchanged poses/joints) + U-folded pink_tube shape"
json.dump(g, open(f"{out}/goal_u.json", "w"), indent=1)
tray = np.load("/tmp/g151_tray_c.npy"); dev = np.load("/tmp/g151_dev_c.npy")
from scipy.spatial import cKDTree
print(f"L={L:.4f} leg={leg:.4f}; carton-frame ext min {Lc.min(0).round(4)} max {Lc.max(0).round(4)}; "
      f"min dist to tray samples {cKDTree(tray).query(Lc)[0].min()*1000:.1f} mm, device {cKDTree(dev).query(Lc)[0].min()*1000:.1f} mm")
