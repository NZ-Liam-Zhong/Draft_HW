import sys,json,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
B={}
for p in st.Traverse():
    if str(p.GetPath()).startswith("/root/Deformables/") and p.IsA(UsdGeom.Mesh) and p.GetAttribute("omniphysics:restShapePoints"):
        L=np.array(p.GetAttribute("points").Get(),float); M=np.array(xc.GetLocalToWorldTransform(p)); W=L@M[:3,:3]+M[3,:3]
        R=np.array(p.GetAttribute("omniphysics:restShapePoints").Get(),float)
        B[p.GetName()]=(W.min(0),W.max(0))
        print(f"{p.GetName():14s} lo={np.round(W.min(0),3)} hi={np.round(W.max(0),3)} rest_z_span={np.ptp(R[:,2])*1000:.1f}mm pts_z_span={np.ptp(W[:,2])*1000:.1f}mm rest-vs-local maxdiff={np.abs(R-L).max()*1000:.1f}mm")
names=sorted(B)
for i,a in enumerate(names):
    for b in names[i+1:]:
        lo=np.maximum(B[a][0],B[b][0]); hi=np.minimum(B[a][1],B[b][1]); ov=hi-lo
        if (ov[:2]>0).all() and ov[2]>-0.003: print("OVERLAP",a,b,np.round(ov*1000,1))
