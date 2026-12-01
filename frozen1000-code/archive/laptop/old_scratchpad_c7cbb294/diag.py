import json, sys
import numpy as np
from pxr import Usd, UsdGeom
pkg = sys.argv[1]; t = json.load(open(f"{pkg}/doab/task_rss.json"))
st = Usd.Stage.Open(f"{pkg}/scene.usda"); cache = UsdGeom.XformCache(); bb = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])
O = lambda p: np.round(np.array(cache.GetLocalToWorldTransform(st.GetPrimAtPath(p)).ExtractTranslation()), 4)
def E(p): r = bb.ComputeWorldBound(st.GetPrimAtPath(p)).ComputeAlignedRange(); return np.round(np.array(r.GetMin()), 4).tolist(), np.round(np.array(r.GetMax()), 4).tolist()
seen = set()
for c in t["success"]["checks"]:
    print(c["measure"], c.get("predicate"), c.get("pred_args"), c["op"], c["value"], json.dumps(c["args"].get("b", ""))[:160], "|", c.get("source", "")[:90])
    for p in [c["args"]["a"]] + ([c["args"]["b"]["frame"]] if isinstance(c["args"].get("b"), dict) and c["args"]["b"].get("frame") else []):
        if p not in seen: seen.add(p); print("   ", p, "origin", O(p).tolist(), "bbox", E(p))
