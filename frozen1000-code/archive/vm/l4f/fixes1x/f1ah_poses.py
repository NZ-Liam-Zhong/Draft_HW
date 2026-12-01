import sys
from pxr import Usd,UsdGeom
import numpy as np
st=Usd.Stage.Open(sys.argv[1]); pre=tuple(sys.argv[2].split(","))
for p in st.Traverse():
  n=p.GetName()
  if n.startswith(pre) and p.GetTypeName() in ("Xform","Mesh","Cube"):
    M=np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
    if p.GetTypeName()=="Mesh" and p.GetAttribute("points").Get() is not None:
      w=np.array(p.GetAttribute("points").Get())@M[:3,:3]+M[3,:3]; print(n,"mesh lo",w.min(0).round(4),"hi",w.max(0).round(4))
    else:
      print(n,p.GetTypeName(),"pos",M[3,:3].round(4))
