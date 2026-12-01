import sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
for pr in st.Traverse():
    n=str(pr.GetPath())
    if not any(k in n for k in sys.argv[2:]): continue
    if pr.IsA(UsdGeom.Mesh) or pr.GetAttribute("omniphysics:restShapePoints"):
        a=pr.GetAttribute("omniphysics:restShapePoints")
        pts=UsdGeom.Mesh(pr).GetPointsAttr().Get()
        if pts is None: continue
        M=np.array(xc.GetLocalToWorldTransform(pr)).T; v=np.array(pts,float); W=v@M[:3,:3].T+M[:3,3]
        print(n,len(v),"apis",[s for s in pr.GetAppliedSchemas()][:6])
        print(" world min",W.min(0).round(4),"max",W.max(0).round(4))
        if a and a.Get() is not None:
            r=np.array(a.Get(),float); print(" rest ptp",np.ptp(r,0).round(4), "rest==pts", np.allclose(r,v,atol=1e-6))
        for at in pr.GetAttributes():
            nm=at.GetName()
            if any(k in nm for k in ("Offset","thickness","restBend","restTri","Stiff","selfColl","particle")) :
                val=at.Get(); s=str(val); print("  ",nm,s[:80] if len(s)<200 else f"<len {len(val)}>")
