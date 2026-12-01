import sys
from pxr import Usd,UsdGeom
import numpy as np
st=Usd.Stage.Open(sys.argv[1]); pre=tuple(sys.argv[2].split(","))
for p in st.Traverse():
  n=p.GetName()
  if p.GetTypeName()=="Mesh" and n.startswith(pre):
    pts=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); M=np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
    w=pts@M[:3,:3]+M[3,:3]; c=w-w.mean(0); u,s,vt=np.linalg.svd(c,full_matrices=False); nrm=vt[2]
    print(n, w.min(0).round(4), w.max(0).round(4), "zmed",round(float(np.median(w[:,2])),4), "tilt_from_vert",round(float(np.degrees(np.arcsin(min(1,abs(nrm[2]))))),1))
