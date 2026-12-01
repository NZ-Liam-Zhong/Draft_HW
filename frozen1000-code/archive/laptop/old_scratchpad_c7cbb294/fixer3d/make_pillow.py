# make_pillow.py CFG.json : case-in-bag goal with each bag shaped as a length-preserving pillow round its closed case
# (generalised from the 00be8c5b run-2 make_goal.py; fixer3d 2026-11-14). Mouth/strip zone (f=0) laid at floor + 0.8 mm,
# keeping the layers' start separation. Bag stays where the prior goal puts it; the case (+ring) is placed at the
# pocket centre (in-bag layout tweak, recorded in cfg).
# cfg: bundle, prior_goal, out_dir, floor, case_h (closed height), top_gap, bot_gap, ring_dz, n_top (top-layer vertex count;
#      default len//2), bags: {bag: {case, ring, offset:[dx,dy] (rigid xy offset of the start mesh, from prior goal or given),
#      ctr_local:[u0,v0] (pocket centre in the bag's start-local xy, from its min corner), a:[au,av] (flat half-size =
#      case half-size + wall gap), t0:[[-u,+u],[-v,+v]] (film distance from the centre where the pillow meets the floor)}}
import json, sys, numpy as np
from pxr import Usd, UsdGeom
C = json.load(open(sys.argv[1])); st = Usd.Stage.Open(C["bundle"] + "/scene.usda"); out = C["out_dir"]
FL = C["floor"]; ZC = FL + C["bot_gap"] + 0.0008; HC = C["case_h"]; ZMID = ZC + HC / 2
HT = HC / 2 + C["top_gap"]; HB = HC / 2 + C["bot_gap"]
def prof(t, a, t0, H):
    hz = np.sqrt(max((t0 - a) ** 2 - H ** 2, 1e-12))
    if t <= a: return t, 1.0
    if t <= t0: fr = (t - a) / (t0 - a); return a + fr * hz, 1 - fr
    return a + hz + (t - t0), 0.0
g = json.load(open(C["prior_goal"])); g["deformable_points"] = {}; info = {}
for bag, b in C["bags"].items():
    p = st.GetPrimAtPath(f"/root/Deformables/{bag}"); m = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)).T
    W = np.array(p.GetAttribute("points").Get()) @ m[:3, :3].T + m[:3, 3]; n = C.get("n_top") or len(W) // 2
    lo = W.min(0); zlo = lo[2]; off = b.get("offset") or g["poses"][bag][:2]
    c0 = lo[:2] + np.array(b["ctr_local"])            # pocket centre, start frame
    cw = c0 + np.array(off)                          # pocket centre, goal (world)
    N = np.zeros_like(W)
    for k, (x, y, z) in enumerate(W):
        u, v = x - c0[0], y - c0[1]; s = 1 if k < n else -1; H = HT if s > 0 else HB
        pu, fu = prof(abs(u), b["a"][0], b["t0"][0][1 if u >= 0 else 0], H); pu *= np.sign(u) if u else 1
        pv, fv = prof(abs(v), b["a"][1], b["t0"][1][1 if v >= 0 else 0], H); pv *= np.sign(v) if v else 1
        f = min(fu, fv)
        N[k] = [cw[0] + pu, cw[1] + pv, (ZMID + s * H) * f + (FL + 0.0008 + (z - zlo)) * (1 - f)]
    np.save(f"{out}/{bag}_goal.npy", N); g["deformable_points"][bag] = {"file": f"{bag}_goal.npy", "frame": "world"}
    g["poses"].pop(bag, None)
    q = g["poses"].get(b["case"], [0, 0, 0, 0, 0, 0, 1]); g["poses"][b["case"]] = [cw[0], cw[1], ZC, *q[3:7]]
    if b.get("ring"):
        r = g["poses"].get(b["ring"], [0, 0, 0, 0, 0, 0, 1]); g["poses"][b["ring"]] = [cw[0], cw[1], ZC + C["ring_dz"], *r[3:7]]
    info[bag] = {"case_xy": cw.round(4).tolist(), "bag_min": N.min(0).round(4).tolist(), "bag_max": N.max(0).round(4).tolist()}
json.dump(g, open(f"{out}/goal.json", "w"), indent=1); print(json.dumps({"ZC": ZC, "ZMID": ZMID, "HT": HT, "HB": HB, "bags": info}))
