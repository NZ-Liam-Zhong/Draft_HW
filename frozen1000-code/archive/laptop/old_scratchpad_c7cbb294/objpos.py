import json, sys, glob
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
for D in sys.argv[1:]:
    S = D + "/staged"; t = json.load(open(S + "/task_definition.json"))
    st = Usd.Stage.Open(S + "/scene.usda"); xc = UsdGeom.XformCache()
    print("==", D.split("__")[1][:8])
    for k, v in t["native_object_bindings"].items():
        if not v or not v.get("body_paths"): print("  ", k, "unbound"); continue
        p = st.GetPrimAtPath(v["body_paths"][0]); M = np.array(xc.GetLocalToWorldTransform(p))
        kin = p.GetAttribute("physics:kinematicEnabled").Get() if p.HasAttribute("physics:kinematicEnabled") else None
        rb = p.HasAPI(UsdPhysics.RigidBodyAPI)
        bb = UsdGeom.BBoxCache(0, ["default", "render"]).ComputeWorldBound(p).ComputeAlignedRange()
        print(f"   {k:28s} pos {np.round(M[3,:3],3)} rb {int(rb)} kin {kin} size {np.round(np.array(bb.GetSize()),3)} zaxis {np.round(M[2,:3],2)}")
