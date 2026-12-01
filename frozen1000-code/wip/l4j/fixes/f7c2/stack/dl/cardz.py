import sys, numpy as np
from pxr import Usd
st=Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    if not p.GetName().startswith('loose_half'): continue
    a=p.GetAttribute('points'); r=p.GetAttribute('omniphysics:restShapePoints')
    if not a or not a.Get(): continue
    P=np.array(a.Get()); R=np.array(r.Get()) if r and r.Get() else None
    n=len(P); k=12; m=n//k
    print(p.GetPath(), n, 'xform', p.GetAttribute('xformOp:translate').Get() if p.GetAttribute('xformOp:translate') else None)
    print(' pts z per card (mm):', np.round(P[:,2].reshape(k,m).mean(1)*1000,2))
    print(' pts z spread per card (mm):', np.round(np.ptp(P[:,2].reshape(k,m),1)*1000,2))
    if R is not None: print(' rest z per card (mm):', np.round(R[:,2].reshape(k,m).mean(1)*1000,2))
    break
