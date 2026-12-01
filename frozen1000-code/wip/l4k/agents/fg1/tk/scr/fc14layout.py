"""fc14daef goal LAYOUT (static; settled afterwards in Isaac by settle_start.py --pre-goal):
mailer_01..10 each moved rigidly from its REST shape (flat, as built) into the bin, stacked flat (mailer_01 at the bottom),
craft_i held on pocket i's bottom film, re-posed yaw-free, both layers opened as a lens around the craft (seams at mid craft height),
lip (flap) folded over the mouth onto the top layer (the bin is 306 mm, the open mailer 319 mm); mailer_11 = its rest shape (authored layer).
usage: fc14layout.py <bundle_dir> <out_dir> [gap_m=0.0025]"""
import sys, json
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom
D, O = Path(sys.argv[1]), Path(sys.argv[2]); O.mkdir(parents=True, exist_ok=True)
G = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0022  # film-craft clearance
GB, GF = 0.004, 0.0025  # between pockets; folded lip above its top layer
st = Usd.Stage.Open(str(D / 'isaac/scene.usda')); m = json.load(open(D / 'isaac/manifest.json'))
ps = {k: np.asarray(v, int) for k, v in m['particle_sets']['mailers'].items()}
mp = [p for p in st.Traverse() if p.GetName() == 'mailers' and p.IsA(UsdGeom.Mesh)][0]
xf = np.array(UsdGeom.Xformable(mp).ComputeLocalToWorldTransform(0)).T
W = lambda A: (np.c_[np.asarray(A, float), np.ones(len(A))] @ xf.T)[:, :3]
R = W(mp.GetAttribute('omniphysics:restShapePoints').Get())
fvc = np.array(UsdGeom.Mesh(mp).GetFaceVertexCountsAttr().Get()); fvi = np.array(UsdGeom.Mesh(mp).GetFaceVertexIndicesAttr().Get())
cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default', 'render', 'proxy'])
crafts = {}
for p in st.Traverse():
    if p.GetName().startswith('craft_') and p.IsA(UsdGeom.Xform):
        # yaw-free re-pose: world mesh points, the yaw of their min-area rectangle is cancelled (craft aligned with its pocket)
        V = []
        for q in Usd.PrimRange(p):
            if q.IsA(UsdGeom.Mesh):
                M = np.array(UsdGeom.Xformable(q).ComputeLocalToWorldTransform(0)).T
                V.append((np.c_[np.asarray(UsdGeom.Mesh(q).GetPointsAttr().Get(), float), np.ones(1)] @ M.T)[:, :3] if False else
                         (np.c_[np.asarray(UsdGeom.Mesh(q).GetPointsAttr().Get(), float), np.ones(len(UsdGeom.Mesh(q).GetPointsAttr().Get()))] @ M.T)[:, :3])
        V = np.concatenate(V); best = None
        for th_ in np.radians(np.arange(-8, 8.01, 0.05)):
            c_, s_ = np.cos(th_), np.sin(th_); Rz = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]])
            Q = V @ Rz.T; ar = np.prod(Q.max(0)[:2] - Q.min(0)[:2])
            if best is None or ar < best[0]: best = (ar, th_, Rz, Q)
        _, th_, Rz, Q = best
        xfp = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
        t0 = np.array(xfp.ExtractTranslation(), float); q0 = xfp.ExtractRotationQuat()
        q0 = np.array([q0.GetImaginary()[0], q0.GetImaginary()[1], q0.GetImaginary()[2], q0.GetReal()])  # xyzw
        qz = np.array([0, 0, np.sin(th_ / 2), np.cos(th_ / 2)])
        x1, y1, z1, w1 = qz; x2, y2, z2, w2 = q0
        qn = np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])
        crafts[p.GetName()] = (Q.min(0), Q.max(0), Rz @ t0, qn, float(np.degrees(th_)))
X = R.copy()
FLOOR, YWALL_LO, YWALL_HI, XC = 0.754, 0.017, 0.323, 0.435
zb = FLOOR; poses = {}; rep = []
for i in range(1, 11):
    k = f'mailer_{i:02d}'; idx = ps[k]; P = R[idx].copy()
    lv = np.unique(P[:, 2].round(4)); bot = P[:, 2] < lv.min() + 0.0002; top = P[:, 2] > lv.max() - 0.0002; mid = ~bot & ~top
    b0, b1 = P[bot | mid].min(0), P[bot | mid].max(0)  # body = bottom layer + seam ring
    sh = np.array([XC - (b0[0] + b1[0]) / 2, (YWALL_LO + YWALL_HI) / 2 - (b0[1] + b1[1]) / 2, 0.0]); P[:, :2] += sh[:2]; b0 = b0 + sh; b1 = b1 + sh
    lo, hi, tr, qn, yaw = crafts[f'craft_{i:02d}']; th = hi[2] - lo[2]; hx, hy = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2
    cx, cy = (b0[0] + b1[0]) / 2, (b0[1] + b1[1]) / 2
    zbot = zb + 0.001; cbot = zbot + G; ctop = cbot + th; ztop = ctop + G; zm = (zbot + ztop) / 2
    dx = np.maximum(0, np.abs(P[:, 0] - cx) - hx) / max(b1[0] - cx - hx, 0.002)
    up = P[:, 1] > cy
    dy = np.where(up, np.maximum(0, P[:, 1] - cy - hy) / max(b1[1] - cy - hy, 0.002), np.maximum(0, cy - hy - P[:, 1]) / max(cy - hy - b0[1], 0.002))
    t = np.clip(np.maximum(dx, dy), 0, 1)
    zin = np.where(top, ztop, np.where(bot, zbot, zm))
    P[:, 2] = zin + (zm - zin) * t
    # lip (top layer beyond the mouth edge b0[1]) folded 180 deg over the mouth onto the top layer (flap closed), GF above it
    lipwall = top & (P[:, 1] < b0[1] - 1e-4)
    ym = 2 * b0[1] - P[lipwall, 1]
    tq = top & ~lipwall; Tq = P[tq]
    zt = np.array([Tq[np.argsort(np.hypot(Tq[:, 0] - x_, Tq[:, 1] - y_))[:3], 2].mean() for x_, y_ in zip(P[lipwall, 0], ym)])
    P[lipwall, 1] = ym; P[lipwall, 2] = zt + GF
    X[idx] = P
    c_old = (lo + hi) / 2; c_new = np.array([cx, cy, cbot + th / 2]); poses[f'craft_{i:02d}'] = [float(v) for v in tr + (c_new - c_old)] + [float(v) for v in qn]  # xyzw
    rep.append(dict(k=k, zbot=round(zbot, 4), ztop=round(ztop, 4), craft=f'craft_{i:02d}', foot=[round(2 * hx, 4), round(2 * hy, 4)], th=round(th, 4),
                    body=[round(b1[0] - b0[0], 4), round(b1[1] - b0[1], 4)], slack_x=round(b1[0] - b0[0] - 2 * hx, 4), slack_y=round(b1[1] - b0[1] - 2 * hy, 4),
                    n_lipwall=int(lipwall.sum()), yaw_cancel_deg=round(yaw, 2), n_mid=int(mid.sum())))
    zb = ztop + GB
# edge stretch vs rest
E = set(); o = 0
for c in fvc:
    f = fvi[o:o + c]; o += c
    for a_ in range(c): E.add(tuple(sorted((int(f[a_]), int(f[(a_ + 1) % c])))))
E = np.array(sorted(E)); Lr = np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1); Lx = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1)
s = Lx / np.maximum(Lr, 1e-9)
np.save(O / 'mailers_points.npy', X.astype(np.float64))
(O / 'pregoal.json').write_text(json.dumps({"poses": poses, "film": {"mailers": "mailers_points.npy"},
    "_fg1": {"tool": "tk/scr/fc14layout.py", "bundle": str(D), "gap_m": G, "gap_between_m": GB, "fold_gap_m": GF, "stack_top_z": round(zb, 4), "stretch_max": round(float(s.max()), 4),
             "stretch_p99": round(float(np.percentile(s, 99)), 4), "pockets": rep}}, indent=1))
print('stack top', round(zb, 4), 'stretch max %.3f p99 %.3f' % (s.max(), np.percentile(s, 99)))
for r in rep: print(r)
