import sys,numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); bb=UsdGeom.BBoxCache(Usd.TimeCode.Default(),["default","proxy","render"])
for n in ["first_package_mint_pen","first_package_blue_pen","beige_pen","pink_pen"]:
    p=st.GetPrimAtPath(f"/root/Objects/{n}"); r=bb.ComputeUntransformedBound(p).GetRange(); print(n, np.array(r.GetMin()).round(4), np.array(r.GetMax()).round(4))
