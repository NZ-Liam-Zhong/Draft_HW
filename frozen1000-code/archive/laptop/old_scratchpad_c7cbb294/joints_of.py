import json, sys
from pxr import Usd, UsdPhysics
pkg, obj = sys.argv[1], sys.argv[2]
d = json.load(open(f"{pkg}/task_definition.json")); B = d["native_object_bindings"]
root = B[obj]["asset_root"]; st = Usd.Stage.Open(f"{pkg}/scene.usda")
for p in Usd.PrimRange(st.GetPrimAtPath(root)):
    if p.IsA(UsdPhysics.RevoluteJoint) or p.IsA(UsdPhysics.PrismaticJoint):
        j = UsdPhysics.RevoluteJoint(p) if p.IsA(UsdPhysics.RevoluteJoint) else UsdPhysics.PrismaticJoint(p)
        lo, hi = j.GetLowerLimitAttr().Get(), j.GetUpperLimitAttr().Get()
        pos = None
        for a in p.GetAttributes():
            if a.GetName().endswith(":physics:position") and a.GetName().startswith("state:"): pos = a.Get()
        print(p.GetTypeName(), p.GetPath(), "limits", lo, hi, "start", pos, "b0", j.GetBody0Rel().GetTargets(), "b1", j.GetBody1Rel().GetTargets())
