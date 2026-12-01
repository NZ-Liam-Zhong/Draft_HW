import sys, numpy as np
from pxr import Usd, UsdGeom
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
def tri(b):
    Mi=np.linalg.inv(np.array(xc.GetLocalToWorldTransform(b))); T=[]
    for p in Usd.PrimRange(b):
        if not p.IsA(UsdGeom.Mesh) or p.GetName().startswith("collision"): continue
        m=UsdGeom.Mesh(p); Q=np.array(m.GetPointsAttr().Get()); Q=(np.c_[Q,np.ones(len(Q))]@(np.array(xc.GetLocalToWorldTransform(p))@Mi))[:,:3]
        c=m.GetFaceVertexCountsAttr().Get(); idx=m.GetFaceVertexIndicesAttr().Get(); k=0
        for n in c:
            f=idx[k:k+n]; k+=n
            for j in range(1,n-1): T.append(Q[[f[0],f[j],f[j+1]]])
    return np.array(T)
def section(T,ax,t):
    pts=[]
    for tr in T:
        for a,b in ((0,1),(1,2),(2,0)):
            pa,pb=tr[a],tr[b]
            if (pa[ax]-t)*(pb[ax]-t)<0:
                s=(t-pa[ax])/(pb[ax]-pa[ax]); pts.append(pa+s*(pb-pa))
    return np.array(pts)
for i in [int(x) for x in sys.argv[2:]]:
    b=st.GetPrimAtPath(f"/World/asset_{i:04d}/authored/base_link"); T=tri(b); P=T.reshape(-1,3)
    for ax in range(3):
        o=[k for k in range(3) if k!=ax]; lo,hi=P[:,ax].min(),P[:,ax].max(); out=[]
        for t in np.linspace(lo,hi,11)[1:-1]:
            S=section(T,ax,t)
            out.append("%+.3f:%2.0fx%2.0f"%(t,1000*np.ptp(S[:,o[0]]) if len(S) else 0,1000*np.ptp(S[:,o[1]]) if len(S) else 0))
        print(i,"ax",ax," ".join(out))
