import sys
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1])
for path in sys.argv[2:]:
    p=st.GetPrimAtPath(path)
    m=UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
    t=m.ExtractTranslation(); q=m.ExtractRotationQuat()
    pts=None
    for c in Usd.PrimRange(p):
        if c.IsA(UsdGeom.Mesh) or c.IsA(UsdGeom.Points):
            a=UsdGeom.PointBased(c).GetPointsAttr().Get()
            if a:
                cm=UsdGeom.Xformable(c).ComputeLocalToWorldTransform(0)
                w=[cm.Transform(v) for v in a]
                lo=[round(min(v[i] for v in w),4) for i in range(3)]; hi=[round(max(v[i] for v in w),4) for i in range(3)]
                print('  ',c.GetPath(),len(a),lo,hi); break
    print(path,[round(x,4) for x in t],round(q.GetReal(),4),[round(x,4) for x in q.GetImaginary()])
