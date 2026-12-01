import sys,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); X=UsdGeom.XformCache()
for p in st.Traverse():
    path=str(p.GetPath())
    if p.IsA(UsdGeom.Mesh) and "/ring_0" in path and p.HasAPI(UsdPhysics.CollisionAPI):
        P=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(),float); W=np.array(X.GetLocalToWorldTransform(p))
        Q=(np.c_[P,np.ones(len(P))]@W)[:,:3]
        if any(r in path for r in ("ring_01/","ring_02/","ring_03/")): print(path.split("/root/")[-1][:60],len(P),"z %.4f..%.4f"%(Q[:,2].min(),Q[:,2].max()),"xy",Q[:,:2].mean(0).round(4))
