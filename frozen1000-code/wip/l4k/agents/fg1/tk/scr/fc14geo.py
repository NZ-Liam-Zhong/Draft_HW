# static survey of fc14daef bundle: pockets, flap rows, bin interior, crafts
import sys, json
import numpy as np
from pxr import Usd, UsdGeom
D = sys.argv[1]
st = Usd.Stage.Open(D + '/isaac/scene.usda')
m = json.load(open(D + '/isaac/manifest.json'))
ps = m['particle_sets']['mailers']
mp = [p for p in st.Traverse() if p.GetName() == 'mailers' and p.IsA(UsdGeom.Mesh)][0]
P = np.array(UsdGeom.Mesh(mp).GetPointsAttr().Get(), float)
xf = np.array(UsdGeom.Xformable(mp).ComputeLocalToWorldTransform(0)).T
P = (np.c_[P, np.ones(len(P))] @ xf.T)[:, :3]
print('mailers', mp.GetPath(), len(P), 'pts')
for i in range(1, 12):
    k = f'mailer_{i:02d}'; Q = P[ps[k]]
    lt = P[ps[k + '/top/lip_tip_row']].mean(0); fl = P[ps[k + '/top/fold_landing_row']].mean(0)
    print(k, 'lo', Q.min(0).round(3), 'hi', Q.max(0).round(3), 'lip', lt.round(3), 'land', fl.round(3), 'd', round(float(np.linalg.norm(lt - fl)), 4))
cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default', 'render', 'proxy'])
for p in st.Traverse():
    n = p.GetName()
    if n in ('bin_interior', 'white_bin', 'worktop') or (n.startswith('craft_') and p.IsA(UsdGeom.Xform)):
        r = cache.ComputeWorldBound(p).ComputeAlignedRange()
        if r.IsEmpty(): continue
        lo, hi = r.GetMin(), r.GetMax()
        print(f'{str(p.GetPath()):40s} x {lo[0]:.3f}..{hi[0]:.3f} y {lo[1]:.3f}..{hi[1]:.3f} z {lo[2]:.3f}..{hi[2]:.3f}')
if len(sys.argv) > 2:
    for i in range(1, 12):
        Q = P[ps[f'mailer_{i:02d}']]
        print(i, 'zmin %.5f zmean %.5f zmax %.5f' % (Q[:, 2].min(), Q[:, 2].mean(), Q[:, 2].max()))
    rs = mp.GetAttribute('omniphysics:restShapePoints')
    print('restShapePoints', rs.IsValid() and rs.HasValue())
    R = np.array(rs.Get(), float); R = (np.c_[R, np.ones(len(R))] @ xf.T)[:, :3]
    for i in (1, 2, 11):
        Q = R[ps[f'mailer_{i:02d}']]; print('rest', i, Q.min(0).round(4), Q.max(0).round(4))
    print('pts-vs-rest max', np.abs(P - R).max(0).round(4))
    for i in (1,2,3):
        d = P[ps[f'mailer_{i:02d}']] - P[ps['mailer_11']]; print('pocket', i, '- pocket 11 max |d|', np.abs(d).max(0).round(4))
