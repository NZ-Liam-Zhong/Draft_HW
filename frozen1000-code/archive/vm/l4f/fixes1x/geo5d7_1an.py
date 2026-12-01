# fixer1an: geometry survey of 019ff5d7 bundle
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1])
bc = UsdGeom.BBoxCache(0, ["default", "proxy", "render", "guide"])
def bb(p):
    r = bc.ComputeWorldBound(p).ComputeAlignedRange(); return np.round(np.array(r.GetMin()),4), np.round(np.array(r.GetMax()),4)
keys = sys.argv[2].split(",")
for p in st.Traverse():
    s = str(p.GetPath())
    if not any(k in s for k in keys): continue
    if s.count("/") > int(sys.argv[3]) : continue
    extra = ""
    if p.GetTypeName() == "Mesh":
        pts = p.GetAttribute("points").Get(); extra = "npts %d" % (len(pts) if pts else 0)
    apis = [a for a in p.GetAppliedSchemas()][:4]
    lo, hi = bb(p)
    print(s, p.GetTypeName(), lo, hi, (hi-lo)*1000, extra, apis)
