import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
for i in range(2,9):
    b=st.GetPrimAtPath(f"/World/asset_{i:04d}/authored/base_link"); Mi=np.linalg.inv(np.array(xc.GetLocalToWorldTransform(b)))
    for kind in ("vis","col"):
        P=[];names=[]
        for p in Usd.PrimRange(b):
            if not p.IsA(UsdGeom.Mesh): continue
            isc=p.HasAPI(UsdPhysics.CollisionAPI)
            if (kind=="col")!=isc: continue
            names.append((p.GetName(), p.GetAttribute("physics:approximation").Get() if isc else ""))
            Q=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); P.append((np.c_[Q,np.ones(len(Q))]@(np.array(xc.GetLocalToWorldTransform(p))@Mi))[:,:3])
        if not P: continue
        P=np.vstack(P); print(i,kind,names[:4],len(names),"lo",P.min(0).round(3),"hi",P.max(0).round(3))
        if kind=="col":
          for ax in range(3):
            o=[k for k in range(3) if k!=ax]; lo,hi=P[:,ax].min(),P[:,ax].max(); prof=[]
            for t0 in np.linspace(lo,hi,7)[:-1]:
                m=(P[:,ax]>=t0)&(P[:,ax]<=t0+(hi-lo)/6); prof.append(round(float(np.hypot(P[m][:,o[0]],P[m][:,o[1]]).max()) if m.sum() else -1,3))
            print("   ax",ax,"radial max lo->hi",prof)
