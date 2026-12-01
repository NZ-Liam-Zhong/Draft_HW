import json, sys
import numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
comps = json.loads(sys.argv[2])
Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(B["yellow_compartment_bin"]))); Rb = Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=1, keepdims=True)
print("bin world pos", Mb[3, :3].round(4), "body x in world", Rb[0].round(3), "body y", Rb[1].round(3))
for k in sorted(B):
    if not k.startswith(("prepacked", "spool_", "extra")): continue
    p = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(B[k])))[3, :3]; l = (p - Mb[3, :3]) @ np.linalg.inv(Rb)
    inn = [i + 1 for i, c in enumerate(comps) if c["lo"][0] <= l[0] <= c["hi"][0] and c["lo"][1] <= l[1] <= c["hi"][1]]
    print(k, "local", l.round(3), "in comps", inn)
