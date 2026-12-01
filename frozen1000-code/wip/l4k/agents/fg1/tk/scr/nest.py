import sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); bc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default','render','proxy'])
pay = {}
for p in st.GetPrimAtPath('/root/Objects').GetChildren():
    if p.GetName().startswith('existing_payload'):
        r = bc.ComputeWorldBound(p).ComputeAlignedRange(); pay[p.GetName()] = (r.GetMin(), r.GetMax())
for f in st.GetPrimAtPath('/root/Deformables').GetChildren():
    if not f.GetName().startswith('existing_parcel') or 'material' in f.GetName(): continue
    pts = []
    for q in Usd.PrimRange(f):
        if q.IsA(UsdGeom.PointBased):
            xf = UsdGeom.Xformable(q).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            pts = [xf.Transform(v) for v in UsdGeom.PointBased(q).GetPointsAttr().Get()]; break
    out = []
    for n, (lo, hi) in sorted(pay.items()):
        cx, cy = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2; hx, hy = (hi[0]-lo[0])/4, (hi[1]-lo[1])/4
        inn = [v for v in pts if abs(v[0]-cx) < hx and abs(v[1]-cy) < hy]
        a = sum(v[2] > hi[2] - 0.003 for v in inn); b = sum(v[2] < lo[2] + 0.003 for v in inn)
        out.append(f"{n[-2:]}:{a}/{b}")
    zs = sorted(v[2] for v in pts)
    print(f.GetName(), len(pts), f"z {zs[0]:.3f}..{zs[-1]:.3f}", ' '.join(out))
