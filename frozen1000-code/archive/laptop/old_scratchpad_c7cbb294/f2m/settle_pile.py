"""settle_pile.py SCENE [CLEAR=0.0003] : fixer2m geometry fix (ruling 2): asset_0009 (kinematic pile, triangle-mesh collision) standing discs
float 5.8-6.5 mm above the bin floor. Translate each connected component with a floor gap > 1 mm along -floor normal so its lowest
rim point sits CLEAR above the floor plane (bin asset_0008 body frame: m.p = -0.0333, m = (0.001,-0.1392,0.9902), origin world
(0.0119,-0.175,0.517)). Same shift applied to the visual and the collision mesh. Writes overs on the root layer."""
import sys, json, numpy as np
from pxr import Usd, UsdGeom, Vt, Gf
S = sys.argv[1]; CLEAR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0003
st = Usd.Stage.Open(S); st.SetEditTarget(st.GetRootLayer()); xc = UsdGeom.XformCache()
O = np.array([0.0119, -0.175, 0.517]); m = np.array([0.001, -0.1392, 0.9902]); m /= np.linalg.norm(m)
rep = []
for mp in ["/World/asset_0009/authored/base_link/visual_000/yellow_bin_1_initial_parts_001", "/World/asset_0009/authored/base_link/collision_0"]:
    q = st.GetPrimAtPath(mp); me = UsdGeom.Mesh(q); P = np.array(me.GetPointsAttr().Get(), float); M = np.array(xc.GetLocalToWorldTransform(q))
    W = (np.c_[P, np.ones(len(P))] @ M)[:, :3] - O
    idx = np.array(me.GetFaceVertexIndicesAttr().Get()); cnt = np.array(me.GetFaceVertexCountsAttr().Get()); par = np.arange(len(P))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    o = 0
    for n in cnt:
        r0 = f(idx[o])
        for k in idx[o + 1:o + n]:
            rk = f(k)
            if rk != r0: par[rk] = r0
        o += n
    roots = np.array([f(i) for i in range(len(P))]); Minv3 = np.linalg.inv(M)[:3, :3]
    for c in np.unique(roots):
        s = roots == c; gap = (W[s] @ m).min() + 0.0333
        if gap <= 0.001: rep.append({"mesh": mp.split("/")[-1], "centre_body": W[s].mean(0).round(4).tolist(), "gap_m": round(gap, 5), "moved": False}); continue
        d = -(gap - CLEAR) * m; P[s] += d @ Minv3
        rep.append({"mesh": mp.split("/")[-1], "centre_body": W[s].mean(0).round(4).tolist(), "gap_m": round(gap, 5), "shift_world_m": d.round(5).tolist(), "moved": True})
    me.GetPointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, p)) for p in P]))
    me.GetExtentAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, P.min(0))), Gf.Vec3f(*map(float, P.max(0)))]))
bl = st.GetPrimAtPath("/World/asset_0009/authored/base_link")
bl.SetCustomDataByKey("fixer2m_pile_settle", "geometry fix (ruling 2, not a task change): asset_0009 kinematic pile discs floated 5.8-6.5 mm above the bin floor; each standing disc translated along -floor normal to %.1f mm clearance (visual+collision). The tilted flat disc in C4's downhill gap is kept: source raw_video.mp4 t~2 s (twin initial frame) shows a disc lying tilted at the near (-y) end of compartment 4." % (CLEAR * 1000))
st.GetRootLayer().Save(); json.dump(rep, open(S + ".pile_settle_f2m.json", "w"), indent=1)
print(sum(r["moved"] for r in rep), "components moved;", [r["gap_m"] for r in rep if r["mesh"] == "collision_0"])
