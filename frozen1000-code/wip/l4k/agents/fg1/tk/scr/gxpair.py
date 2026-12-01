import sys, numpy as np, json
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default','render','proxy'])
P = {}; M = {}
for p in st.Traverse():
    n = p.GetName()
    if n.startswith('source_pouch_') and n not in P and p.IsA(UsdGeom.Mesh):
        pts = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); xf = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
        w = pts @ xf[:3,:3] + xf[3,:3]; P[n] = (w.min(0), w.max(0))
    if n.startswith('source_metal_') and n not in M and p.IsA(UsdGeom.Xformable) and not p.GetParent().GetName().startswith('source_metal_'):
        r = cache.ComputeWorldBound(p).ComputeAlignedRange(); M[n] = (np.array(r.GetMin()), np.array(r.GetMax()))
print(len(P), len(M), file=sys.stderr)
out = {}
for m, (lo, hi) in sorted(M.items()):
    c = (lo+hi)/2
    d = sorted((float(np.linalg.norm(c[:2]-(a+b)[:2]/2)), p) for p, (a, b) in P.items())
    own = 'source_pouch_' + m.split('_')[-1]
    ins = [p for p, (a, b) in P.items() if a[0] <= c[0] <= b[0] and a[1] <= c[1] <= b[1]]
    out[m] = {'c': c.round(4).tolist(), 'size': (hi-lo).round(4).tolist(), 'nearest': d[0][1], 'dnear': round(d[0][0],4), 'own_d': round(next(x for x, p in d if p == own),4) if own in P else None, 'inside_xy': ins}
json.dump({'metals': out, 'pouches': {p: [a.round(4).tolist(), b.round(4).tolist()] for p, (a, b) in P.items()}}, open(sys.argv[2], 'w'), indent=0)
mis = {m: v for m, v in out.items() if v['nearest'] != 'source_pouch_' + m.split('_')[-1]}
print('mismatched', len(mis)); [print(m, v) for m, v in list(mis.items())[:8]]
