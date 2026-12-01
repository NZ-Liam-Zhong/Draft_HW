import sys
from pxr import Usd, UsdGeom
import numpy as np
st=Usd.Stage.Open(sys.argv[1])
for n in sys.argv[2:]:
    p=st.GetPrimAtPath(n); m=UsdGeom.Mesh(p); P=np.array(m.GetPointsAttr().Get())
    X=UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0); W=np.array([X.Transform(tuple(map(float,q))) for q in P])
    print(n,len(W)); 
    for q in W[np.argsort(W[:,1])][::3]: print(' ',np.round(q,4))
