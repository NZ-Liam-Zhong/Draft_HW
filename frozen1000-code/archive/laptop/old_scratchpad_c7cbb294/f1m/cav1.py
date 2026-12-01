import json,sys,numpy as np
from pxr import Usd,UsdGeom
D="/home/test/rss/fixes1c/egoinfinity__7ea35b0d99a940c7837851d9715e0339"
st=Usd.Stage.Open(D+"/film/isaac/scene.usda")
for p in st.Traverse():
    n=p.GetPath().pathString
    if any(k in n for k in ("case_03","insert_03")) and n.count("/")<=5:
        x=UsdGeom.Xformable(p) if p.IsA(UsdGeom.Xformable) else None
        m=UsdGeom.XformCache().GetLocalToWorldTransform(p) if x else None
        pts=p.GetAttribute("points").Get() if p.HasAttribute("points") else None
        print(n,p.GetTypeName(),[a.GetName() for a in p.GetAttributes() if "xformOp" in a.GetName()][:4], None if m is None else list(m.ExtractTranslation()), None if pts is None else (len(pts),np.array(pts).min(0).round(4),np.array(pts).max(0).round(4)))
