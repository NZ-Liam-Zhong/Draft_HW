import sys, shutil, json
from pxr import Usd, UsdPhysics
src, dst = sys.argv[1:3]; shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
m = json.load(open(dst + "/manifest.json")); st = Usd.Stage.Open(dst + "/" + m["stage"])
for p in st.Traverse():
    if p.GetName() == "seated_0" and "/Mechanisms/screw_" in str(p.GetPath()):
        j = UsdPhysics.Joint(p); j.GetBreakTorqueAttr().Set(1e9); j.GetBreakForceAttr().Set(1e9); print("unbreakable", p.GetPath())
st.GetRootLayer().Save()
