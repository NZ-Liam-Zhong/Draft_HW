import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
rack=st.GetPrimAtPath("/World/asset_0001/authored/base_link")
M=np.array(xc.GetLocalToWorldTransform(rack)); Mi=np.linalg.inv(M)
print("rack M\n",M.round(3))
print("rack apis",rack.GetAppliedSchemas(), [ (a.GetName(),a.Get()) for a in rack.GetAttributes() if 'physics' in a.GetName()])
def L(p):
    P=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); return (np.c_[P,np.ones(len(P))]@(np.array(xc.GetLocalToWorldTransform(p))@Mi))[:,:3]
rings=[]
for p in Usd.PrimRange(rack):
    if p.IsA(UsdGeom.Mesh) and "Torus" in p.GetName():
        Q=L(p); lo,hi=Q.min(0),Q.max(0); c=(lo+hi)/2; rings.append((p.GetName(),c,(hi-lo)/2,len(Q)))
rings.sort(key=lambda r:(-r[1][2],r[1][0]))
for r in rings: print(r[0],r[1].round(3),r[2].round(4),r[3])
others=[p for p in Usd.PrimRange(rack) if p.IsA(UsdGeom.Mesh) and "Torus" not in p.GetName()]
for p in others:
    Q=L(p); print("other",p.GetPath(),Q.min(0).round(3),Q.max(0).round(3),len(Q), p.HasAPI(UsdPhysics.CollisionAPI))
ex=st.GetPrimAtPath("/World/asset_0014")
for p in Usd.PrimRange(ex):
    if p.IsA(UsdGeom.Mesh):
        Q=L(p); print("ex",p.GetPath(),Q.min(0).round(3),Q.max(0).round(3),len(Q),p.HasAPI(UsdPhysics.CollisionAPI), UsdGeom.Imageable(p).ComputePurpose())
        if 'collision' in p.GetName():
            # histogram per ring
            for r in rings:
                c=r[1]; d=np.hypot(Q[:,0]-c[0],Q[:,1]-c[1]); m=(d<0.04)&(Q[:,2]>c[2]-0.15)&(Q[:,2]<c[2]+0.02)
                print("  ring",r[0],int(m.sum()))
