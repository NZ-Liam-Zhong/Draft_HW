import sys
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); p=st.GetPrimAtPath(sys.argv[2])
for a in p.GetAttributes():
    v=a.Get()
    s=str(v); print(a.GetName(), (s[:120] if s else s), (len(v) if hasattr(v,'__len__') and not isinstance(v,str) else ''))
