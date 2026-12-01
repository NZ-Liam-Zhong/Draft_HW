import sys, json, numpy as np
from pxr import Usd, UsdGeom
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache(); out={}
for i in range(2,9):
    b=st.GetPrimAtPath(f"/World/asset_{i:04d}/authored/base_link"); Mi=np.linalg.inv(np.array(xc.GetLocalToWorldTransform(b)))
    for p in Usd.PrimRange(b):
        if p.IsA(UsdGeom.Mesh) and not p.GetName().startswith("collision"):
            m=UsdGeom.Mesh(p); Q=np.array(m.GetPointsAttr().Get()); Q=(np.c_[Q,np.ones(len(Q))]@(np.array(xc.GetLocalToWorldTransform(p))@Mi))[:,:3]
            out[i]={"P":Q.round(4).tolist(),"c":list(m.GetFaceVertexCountsAttr().Get()),"idx":list(m.GetFaceVertexIndicesAttr().Get())}
json.dump(out,open(sys.argv[2],"w"))
