import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
def pts(root, sub):
    out=[]
    for p in Usd.PrimRange(st.GetPrimAtPath(root)):
        if p.IsA(UsdGeom.Mesh) and sub in p.GetName():
            P=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); out.append(((np.c_[P,np.ones(len(P))]@np.array(c.GetLocalToWorldTransform(p)))[:,:3], p.GetName()))
    return out
A=pts(sys.argv[2], sys.argv[4]); B=pts(sys.argv[3], sys.argv[5])
for a,na in A:
    best=min((np.min(np.linalg.norm(a[:,None]-b[None],axis=2)),nb) for b,nb in B)
    print(na, round(best[0]*1000,1),"mm to",best[1])
