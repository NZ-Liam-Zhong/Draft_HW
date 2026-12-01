import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache(); n=0
for p in st.Traverse():
    if p.GetName()=="__FixloopThickCollider":
        n+=1
        if n<=3 or "asset_000" in str(p.GetPath()):
            b=p.GetParent(); Mi=np.linalg.inv(np.array(xc.GetLocalToWorldTransform(b)))
            print(p.GetPath(), p.GetTypeName(), p.GetAppliedSchemas(), {a.GetName():a.Get() for a in p.GetAttributes() if not a.GetName().startswith("primvars")} if p.GetTypeName()!="Mesh" else "")
            if p.IsA(UsdGeom.Mesh):
                P=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); Q=(np.c_[P,np.ones(len(P))]@(np.array(xc.GetLocalToWorldTransform(p))@Mi))[:,:3]
                print("   mesh pts",len(P),Q.min(0).round(3),Q.max(0).round(3), p.GetAttribute("physics:approximation").Get(), p.GetAttribute("physics:collisionEnabled").Get(), p.GetCustomData())
print("total",n)
