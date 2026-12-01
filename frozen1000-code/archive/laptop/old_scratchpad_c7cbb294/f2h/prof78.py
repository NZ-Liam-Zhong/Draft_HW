import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
rack=st.GetPrimAtPath("/World/asset_0001/authored/base_link")
print("rack M\n",np.array(xc.GetLocalToWorldTransform(rack)).round(3))
for p in Usd.PrimRange(rack):
    if p.IsA(UsdGeom.Mesh) and "Torus" in p.GetName() and p.GetName() in ("Torus_048","Torus_049","Torus_050","Torus_056"):
        print(p.GetPath(), np.array(xc.GetLocalToWorldTransform(p)).round(3).tolist())
for i in range(2,9):
    b=st.GetPrimAtPath(f"/World/asset_{i:04d}/authored/base_link"); Mi=np.linalg.inv(np.array(xc.GetLocalToWorldTransform(b)))
    P=[]
    for p in Usd.PrimRange(b):
        if p.IsA(UsdGeom.Mesh) and 'collision' not in p.GetName():
            Q=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); P.append((np.c_[Q,np.ones(len(Q))]@(np.array(xc.GetLocalToWorldTransform(p))@Mi))[:,:3])
    P=np.vstack(P); lo,hi=P.min(0),P.max(0)
    ax=int(np.argmax(hi-lo)); o=[k for k in range(3) if k!=ax]
    print(i,"lo",lo.round(3),"hi",hi.round(3),"axis",ax, "world pos",np.array(xc.GetLocalToWorldTransform(b))[3,:3].round(3))
    for t in np.linspace(lo[ax],hi[ax],9):
        m=np.abs(P[:,ax]-t)<(hi[ax]-lo[ax])/16
        if m.sum(): print("   %.3f  w=%.3f x %.3f"%(t,np.ptp(P[m][:,o[0]]),np.ptp(P[m][:,o[1]])))
