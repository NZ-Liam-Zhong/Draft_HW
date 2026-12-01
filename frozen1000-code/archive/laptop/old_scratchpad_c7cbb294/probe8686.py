import sys,json
from pxr import Usd,UsdGeom,Gf
st=Usd.Stage.Open(sys.argv[1]); c=UsdGeom.XformCache(); bb=UsdGeom.BBoxCache(Usd.TimeCode.Default(),["default","render","proxy","guide"])
info=json.load(open(sys.argv[2]))
for n,o in info["objects"].items():
    p=st.GetPrimAtPath(o.get("body_prim") or o["asset_root"])
    if not p: p=st.GetPrimAtPath(o["asset_root"])
    m=c.GetLocalToWorldTransform(p); r=bb.ComputeWorldBound(p).ComputeAlignedRange()
    print(n,p.GetPath(),[round(v,4) for v in m.ExtractTranslation()],"min",[round(v,3) for v in r.GetMin()],"max",[round(v,3) for v in r.GetMax()])
m=c.GetLocalToWorldTransform(st.GetPrimAtPath("/World/asset_0011/authored/base_link"))
print("0011 rows",[[round(m[i][j],3) for j in range(3)] for i in range(4)])
