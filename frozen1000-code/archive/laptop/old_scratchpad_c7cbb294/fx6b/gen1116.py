"""gen1116.py (fixer6b, 2026-11-14) -- GX011116 erect-box goal for cardboard_blank_1 (coordinator-approved goal
tooling: fold the blank along its hinge rows, tuck the end flaps, keep edge lengths).

  python gen1116.py BLANK_NPZ MANIFEST OUT_DIR [--theta-dust 20] [--theta-short 12] [--tip-gap 0.00075]
                    [--centre -0.49 0.0] [--bottom-z Z] [--yaw-deg 0]

BLANK_NPZ (from the export, USD point order): W (start world points), F (faces), net (cardboard_blank.obj vertices,
same order -- checked: the rest shape IS the net, edge error 5e-8).
The net (twin run/make_assets.py sleeve(.01,.004)): a collapsed sleeve, cross-section polyline
(0,0)->(W,0)->(W+sx,gap)->(sx,gap)->(0,0) = panels k0 bottom (W), k1 side (H), k2 top (W), k3 side (H), length L along
y; flaps past y<0 (end0) and y>L (end1): the LONG tuck flap (H+0.022) on k0 at end0 and on k2 at end1, a SHORT flap
(0.65 H) on the other broad panel, DUST flaps (0.34 W) on k1/k3.
Every fold is a rigid rotation of whole mesh-row bands about a mesh row line, so every edge keeps its length.
Construction (box frame X across, Y along, Z up, k0 at Z=0):
  sleeve erected to the W x H rectangle;
  dust flaps folded in, over-folded by --theta-dust (lean into the box; springback ~14 deg leaves them ~90);
  long flap: end wall up to its last mesh row under H (r1), the next row band (r1..r2) angled in to bring the tip
    under the opposite broad panel at --tip-gap below it, the tip (r2..end) parallel under that panel (tucked);
  short flap on the opposite broad panel: folded down OUTSIDE the end wall, --theta-short short of 90 (the tip has
    to pass under that panel's edge, so the short flap cannot hang inside; a hinge cannot over-fold into the wall).
Writes OUT_DIR/cardboard_blank_1_goal.npy (world, USD order) and OUT_DIR/gen1116.json (params, edge check,
self-clearance, set centroids, the converted-check readings on the analytic goal)."""
import argparse, json, math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("npz"); ap.add_argument("manifest"); ap.add_argument("out")
ap.add_argument("--theta-dust", type=float, default=20.0)
ap.add_argument("--theta-short", type=float, default=12.0)
ap.add_argument("--tip-gap", type=float, default=0.00075)
ap.add_argument("--centre", type=float, nargs=2, default=[-0.49, 0.0])
ap.add_argument("--bottom-z", type=float, default=None)
ap.add_argument("--yaw-deg", type=float, default=0.0)
a = ap.parse_args()

L, Wd, H, gap = .23, .15, .055, .004
sx = math.sqrt(H * H - gap * gap)
d = np.load(a.npz)
Wst, F, net = d["W"], d["F"], d["net"]
n = len(net)

C = np.array([[0, 0], [Wd, 0], [Wd + sx, gap], [sx, gap], [0, 0]], float)
Cb = np.array([[0, 0], [Wd, 0], [Wd, H], [0, H], [0, 0]], float)
NIN = np.array([[0, 0, 1], [-1, 0, 0], [0, 0, -1], [1, 0, 0]], float)
seg_k = np.zeros(n, int); seg_t = np.zeros(n)
for i, (x, y, z) in enumerate(net):
    best = None
    for k in range(4):
        p0, p1 = C[k], C[k + 1]
        v = p1 - p0
        t = float(np.dot([x - p0[0], z - p0[1]], v) / np.dot(v, v))
        if t < -1e-6 or t > 1 + 1e-6:
            continue
        dd = float(np.linalg.norm(np.array([x, z]) - (p0 + t * v)))
        if best is None or dd < best[0]:
            best = (dd, k, min(max(t, 0.0), 1.0))
    assert best is not None and best[0] < 1e-6, (i, x, y, z, best)
    _, seg_k[i], seg_t[i] = best
end = np.where(net[:, 1] < -1e-9, 0, np.where(net[:, 1] > L + 1e-9, 1, -1))
s = np.where(end == 0, -net[:, 1], np.where(end == 1, net[:, 1] - L, 0.0))

def kind(k, e):
    if k % 2 == 1:
        return "dust"
    return "long" if (k == 0 and e == 0) or (k == 2 and e == 1) else "short"

# long-flap mesh rows (the flap patch rows along its length)
LONG = H + .022
nf = max(2, round(LONG / .01))
rows = np.array([LONG * j / nf for j in range(nf + 1)])
r1 = float(rows[rows < H - 1e-9].max())
r2 = float(rows[rows > r1 + 1e-9].min())
depth = H - a.tip_gap  # tip depth along the hinge panel's inward normal
assert r1 < depth < r2, (r1, depth, r2)
alpha2 = math.pi - math.asin((depth - r1) / (r2 - r1))

def pieces(kd):
    if kd == "dust":
        return [(0.0, math.radians(90 + a.theta_dust))]
    if kd == "short":
        return [(0.0, math.radians(90 - a.theta_short))]
    return [(0.0, math.pi / 2), (r1, alpha2), (r2, math.pi)]

def flap_pos(hinge, o, nin, sv, pcs):
    p = hinge.copy()
    for j, (s0, al) in enumerate(pcs):
        s1 = pcs[j + 1][0] if j + 1 < len(pcs) else 1e9
        seg = max(0.0, min(sv, s1) - s0)
        p = p + seg * (math.cos(al) * o + math.sin(al) * nin)
        if sv <= s1:
            break
    return p

B = np.zeros((n, 3))
piece = np.empty(n, object)
for i in range(n):
    k, t = seg_k[i], seg_t[i]
    xz = Cb[k] + t * (Cb[k + 1] - Cb[k])
    if end[i] < 0:
        B[i] = [xz[0], net[i, 1], xz[1]]
        piece[i] = f"body{k}"
        continue
    e = end[i]
    hinge = np.array([xz[0], 0.0 if e == 0 else L, xz[1]])
    o = np.array([0, -1.0 if e == 0 else 1.0, 0])
    kd = kind(k, e)
    B[i] = flap_pos(hinge, o, NIN[k], s[i], pieces(kd))
    piece[i] = f"{kd}{k}e{e}"

# edge-length check (every face edge)
E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
le = lambda V: np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
edge_err = float(np.abs(le(B) - le(net)).max())

# self clearance: vertex pairs closer than 1.2 mm that are > 2 mesh rings apart
adj = [set() for _ in range(n)]
for u, v in E:
    adj[u].add(v); adj[v].add(u)
def ring2(i):
    r = set(adj[i]) | {i}
    for j in list(adj[i]):
        r |= adj[j]
    return r
tree = cKDTree(B)
close = []
for i, j in tree.query_pairs(0.0012):
    if j not in ring2(i):
        close.append((float(np.linalg.norm(B[i] - B[j])), str(piece[i]), str(piece[j]), int(i), int(j)))
close.sort()

# place: bottom panel down, centred at --centre, yaw about z
c0 = np.array([Wd / 2, L / 2, 0.0])
yaw = math.radians(a.yaw_deg)
R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
bz = a.bottom_z
if bz is None:
    raise SystemExit("--bottom-z required (pile top + clearance)")
G = (B - c0) @ R.T + np.array([a.centre[0], a.centre[1], bz])

# the converted checks on the analytic goal
ps = json.load(open(a.manifest))["particle_sets"]["cardboard_blank_1"]
cen = {k: G[np.array(v)].mean(0) for k, v in ps.items()}
Pb = G[np.array(ps["broad_bottom"])]; Pt = G[np.array(ps["broad_top"])]
cb = Pb.mean(0); _, _, Vt = np.linalg.svd(Pb - cb); nrm = Vt[-1]
def plane_off(P, Q):
    cq = Q.mean(0); _, _, V = np.linalg.svd(Q - cq); return float(np.abs((P - cq) @ V[-1]).mean())
St = Wst
res = {
    "params": vars(a), "rows_long": rows.round(5).tolist(), "r1": r1, "r2": r2, "alpha2_deg": math.degrees(alpha2),
    "edge_len_max_err_m": edge_err, "n_close_pairs_lt_1p2mm": len(close), "closest": close[:15],
    "pieces": {str(p): int((piece == p).sum()) for p in sorted(set(piece))},
    "goal_bbox": [G.min(0).round(4).tolist(), G.max(0).round(4).tolist()],
    "check0_end0_tuck_lip_m": float(np.linalg.norm(cen["end0_tuck"] - cen["end0_lip"])),
    "check1_end1_tuck_lip_m": float(np.linalg.norm(cen["end1_tuck"] - cen["end1_lip"])),
    "check2_plane_offset_goal_m": plane_off(Pt, Pb),
    "check2_plane_offset_start_m": plane_off(St[np.array(ps["broad_top"])], St[np.array(ps["broad_bottom"])]),
    "check2_centroid_dist_start_m": float(np.linalg.norm(St[np.array(ps["broad_top"])].mean(0) - St[np.array(ps["broad_bottom"])].mean(0))),
    "check3_centroid_to_target_m": float(np.linalg.norm(G.mean(0) - np.array([-0.49, 0, 0.08]))),
}
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
np.save(out / "cardboard_blank_1_goal.npy", G)
(out / "gen1116.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps({k: v for k, v in res.items() if k not in ("closest", "rows_long", "params")}, default=str))
print("closest", close[:8])
