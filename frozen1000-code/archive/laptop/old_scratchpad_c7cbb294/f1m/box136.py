import numpy as np
from pxr import Usd,UsdGeom
st=Usd.Stage.Open("/home/test/rss/fixes1g/egoinfinity__GX011136_48ba5de1c9ed/acc_bundle/isaac/scene.usda")
bc=UsdGeom.BBoxCache(0,["default","render","proxy","guide"],useExtentsHint=False)
for p in st.Traverse():
    n=p.GetPath().pathString
    if ("carton" in n.lower() or "cardboard" in n.lower() or "roller" in n.lower()) and n.count("/")<=4:
        r=bc.ComputeWorldBound(p).ComputeAlignedRange(); print(n[-70:],p.GetTypeName(),np.round(r.GetMin(),4),np.round(r.GetMax(),4))
