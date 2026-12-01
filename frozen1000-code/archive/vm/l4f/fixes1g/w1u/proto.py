import json, sys, math, numpy as np
sys.path.insert(0, ".")
import wrap1uw as W
z = np.load("probe.npz"); Rw, W0, tri = z["Rw"], z["W"], z["tri"].reshape(-1, 3)
d = json.load(open("probe.json")); st, geo = d["strips"], d["geo"]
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
P = json.load(open(sys.argv[1]))
Xr = P["X_r_carton"]; zc = P["zc_carton"]; cx = Xr - 0.1095
in_lo = np.array([-0.123 - cx, -0.047, -0.045 - zc]); in_hi = np.array([0.1252 - cx, 0.047, 0.045 - zc])
X, bodies, rep, E, lr = W.build(Rw, W0, tri, groups, boxes, in_lo, in_hi, P)
# SAT strip boxes different groups
def obb_sep(p1, R1, h1, p2, R2, h2):
    axes = [R1[:, i] for i in range(3)] + [R2[:, i] for i in range(3)]
    axes += [np.cross(R1[:, i], R2[:, j]) for i in range(3) for j in range(3)]
    best = -np.inf
    for ax in axes:
        n = np.linalg.norm(ax)
        if n < 1e-9: continue
        ax = ax / n
        r1 = sum(h1[i] * abs(R1[:, i] @ ax) for i in range(3)); r2 = sum(h2[i] * abs(R2[:, i] @ ax) for i in range(3))
        best = max(best, abs((p2 - p1) @ ax) - r1 - r2)
    return best
half = {k: g["half"][k] for g in groups for k in g["half"]}
ks = sorted(bodies); sep = []
for a_ in ks:
    for b_ in ks:
        if a_ < b_ and a_[-1] != b_[-1]:
            sep.append((round(obb_sep(*bodies[a_], half[a_], *bodies[b_], half[b_]) * 1000, 2), a_, b_))
rep["strip_pair_sep_min_mm"] = min(sep)
print(json.dumps(rep))
for k in ks: print(k, np.round(bodies[k][0] * 1000, 1).tolist())
np.save("X_proto.npy", X)
