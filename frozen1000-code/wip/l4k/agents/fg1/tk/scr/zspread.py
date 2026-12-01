# z spread of a film mesh's points vs its restShapePoints (world)
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); name = sys.argv[2]
mp = [p for p in st.Traverse() if p.GetName() == name and p.IsA(UsdGeom.Mesh)][0]
xf = np.array(UsdGeom.Xformable(mp).ComputeLocalToWorldTransform(0)).T
def W(a): A = np.array(a, float); return (np.c_[A, np.ones(len(A))] @ xf.T)[:, :3]
P = W(UsdGeom.Mesh(mp).GetPointsAttr().Get()); rs = mp.GetAttribute('omniphysics:restShapePoints')
print(name, len(P), 'pts z %.4f..%.4f' % (P[:, 2].min(), P[:, 2].max()), 'hist', np.histogram(P[:, 2], 8)[0].tolist())
if rs.IsValid() and rs.HasValue():
    R = W(rs.Get()); print('rest z %.4f..%.4f' % (R[:, 2].min(), R[:, 2].max()), 'hist', np.histogram(R[:, 2], 8)[0].tolist(), 'max|P-R|', np.abs(P - R).max(0).round(4))
