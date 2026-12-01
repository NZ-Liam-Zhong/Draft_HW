"""fixer1aa: run the open-seal wrap builder on the probe (numpy only) and report. usage: proto1aa.py params.json [out.npz]"""
import json, sys, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wrap1aa as W


def load(probe_dir=HERE):
    z = np.load(probe_dir / "probe.npz"); Rw, W0, tri = z["Rw"], z["W"], z["tri"].reshape(-1, 3)
    d = json.load(open(probe_dir / "probe.json")); st, geo = d["strips"], d["geo"]
    groups = []
    for i in range(3):
        g = {"A": np.array(st[f"top_{i}_attachment"]["idx"]), "B": np.array(st[f"bottom_{i}_attachment"]["idx"]), "bodies": {}, "half": {}}
        for k in (f"bottom_{i}", f"top_{i}"):
            m = np.array(st[k]["m"]); g["bodies"][k] = (m[3, :3], m[:3, :3].T); g["half"][k] = np.array(st[k]["half"])
        groups.append(g)
    root = np.array(geo["/root/Objects/roller"]["m"])[3, :3]
    boxes = []
    for k, v in geo.items():
        if "/roller/" in k and v["type"] == "Cylinder":
            m = np.array(v["m"]); c = m[3, :3]; off = c[1] - root[1]; r = float(v["radius"]); h = float(v["height"])
            boxes.append((np.array([off - h / 2, -r, -r]), np.array([off + h / 2, r, r])))
    return Rw, W0, tri, groups, boxes


def interior(P):
    Xr = P["X_r_carton"]; zc = P["zc_carton"]; cx = Xr - 0.1095
    in_lo = np.array([-0.123 - cx, -0.047, -0.045 - zc]); in_hi = np.array([P.get("carton_x_hi", 0.1252) - cx, 0.047, 0.045 - zc])
    return in_lo, in_hi, cx


def run(P):
    Rw, W0, tri, groups, boxes = load()
    in_lo, in_hi, cx = interior(P)
    X, bodies, rep, E, lr = W.build(Rw, W0, tri, groups, boxes, in_lo, in_hi, P)
    fixed = rep.pop("_fixed")
    rep.update(W.open_checks(X, W0, groups, bodies, E, P["nA"]))
    rep["pinned_bridge_ratio_min_possible"], rep["pinned_bridge_at"] = W.bridge_bound(X, Rw, E, fixed)
    return X, bodies, rep, E, lr, fixed


if __name__ == "__main__":
    P = json.load(open(sys.argv[1]))
    X, bodies, rep, E, lr, fixed = run(P)
    rep.pop("alloc_R_mm", None)
    print(json.dumps(rep))
    for k in sorted(bodies): print(k, np.round(bodies[k][0] * 1000, 1).tolist())
    if len(sys.argv) > 2:
        np.savez(sys.argv[2], X=X, bodies=json.dumps({k: [v[0].tolist(), v[1].tolist()] for k, v in bodies.items()}))
