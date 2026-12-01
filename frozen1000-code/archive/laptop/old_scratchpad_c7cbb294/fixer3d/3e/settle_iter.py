# settle_iter.py PREV_GOALDIR DUMPDIR OUT_GOALDIR CFG.json : fixed-point goal step (fixer3e)
# The L1 sim's own settled bag shape (dump3e.npz, last frame) becomes the next goal shape, so the goal starts in the
# simulator's equilibrium. Film points inside a case's closed hull (+margin) are projected out: top-layer points over
# the footprint go above the lid, others out through the nearest side wall; bottom-layer points go under the floor plate.
# Cases + rings take their settled poses (minor layout tweak); everything else in the goal is copied unchanged.
# cfg lift_case (+lift_clear): raise the case (and ring) onto the bottom film's top under its footprint
# cfg: {"n_top": int, "bags": {bag: {"case": name, "case_prim": path, "ring": name, "ring_prim": path,
#        "hull": [x0,x1,y0,y1,z0,z1] (case base frame, closed, incl. lid + tab)}}, "margin": 0.0015}
import json, sys, os, shutil, numpy as np
from scipy.spatial.transform import Rotation as Rr
prev, dump, out, cfgp = sys.argv[1:5]
C = json.load(open(cfgp)); os.makedirs(out, exist_ok=True)
D = np.load(dump + "/dump3e.npz"); g = json.load(open(prev + "/goal.json")); M = C.get("margin", 0.0015)
key = lambda p: "B_" + p.replace("/", "|")
rep = {}
for bag, b in C["bags"].items():
    P = D["P_" + bag][-1].copy(); n = C.get("n_top") or len(P) // 2; top = np.arange(len(P)) < n
    B = D[key(b["case_prim"])][-1]; R = Rr.from_quat(B[3:]).as_matrix()
    L = (P - B[:3]) @ R; h = np.array(b["hull"], float); lift = 0.0
    if C.get("lift_case"):
        # the case rests ON the bottom film's highest point under its footprint (+ clearance), not embedded in a crease
        fp = (~top) & (L[:, 0] > h[0]) & (L[:, 0] < h[1]) & (L[:, 1] > h[2]) & (L[:, 1] < h[3]) & (L[:, 2] < (h[4] + h[5]) / 2)
        if fp.any(): lift = max(0.0, float(L[fp, 2].max()) + M + C.get("lift_clear", 0.0006) - h[4])
        h[4] += lift; h[5] += lift
    lo = h[[0, 2, 4]] - M; hi = h[[1, 3, 5]] + M
    ins = np.all((L > lo) & (L < hi), axis=1); moved = []
    for i in np.nonzero(ins)[0]:
        x, y, z = L[i]
        if top[i] and h[0] < x < h[1] and h[2] < y < h[3]:
            L[i, 2] = hi[2]
        elif not top[i] and h[0] < x < h[1] and h[2] < y < h[3] and z < (h[4] + h[5]) / 2:
            L[i, 2] = lo[2]
        else:
            d = [x - lo[0], hi[0] - x, y - lo[1], hi[1] - y]; k = int(np.argmin(d))
            L[i, k // 2] = (lo if k % 2 == 0 else hi)[k // 2]
        moved.append(int(i))
    P2 = L @ R.T + B[:3]
    np.save(f"{out}/{bag}_goal.npy", P2)
    g["deformable_points"][bag] = {"file": f"{bag}_goal.npy", "frame": "world"}
    up = R @ np.array([0, 0, lift])
    g["poses"][b["case"]] = [float(v) for v in np.r_[B[:3] + up, B[3:7]]]
    if b.get("ring_prim") and key(b["ring_prim"]) in D.files:
        Rg = D[key(b["ring_prim"])][-1]; g["poses"][b["ring"]] = [float(v) for v in np.r_[Rg[:3] + up, Rg[3:7]]]
    rep[bag] = {"inside_projected": len(moved), "case_lift_mm": round(lift * 1e3, 2), "case_pose": np.round(g["poses"][b["case"]], 4).tolist()}
json.dump(g, open(out + "/goal.json", "w"), indent=1)
for f in ("prior_goal.json", "cfg.json"):
    if os.path.exists(f"{prev}/{f}") and not os.path.exists(f"{out}/{f}"): shutil.copy(f"{prev}/{f}", f"{out}/{f}")
json.dump({"from_goal": prev, "from_dump": dump, "bags": rep}, open(out + "/settle_iter.json", "w"), indent=1)
print(json.dumps(rep))
