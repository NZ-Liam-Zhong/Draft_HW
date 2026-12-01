# fixer1ak 2026-11-14 (coordinator decision 3): plastic_bag_1 gets an EXPLICIT FLAT goal shape = its as-built rest shape
# (omniphysics:restShapePoints; "bag rest as-built counts as flat" precedent), translated (no rotation) so its footprint centre
# is at the n9 layout target and its lowest point sits on the table (z .75 + restOffset + 0.5 mm). Was: the packer rigidly fit
# the flat rest onto bag_1's START shape (top of the 8-bag stack, draped 12 mm over the stack edges, tilted 1.7 deg) -> NaN/jolts.
# p2: plastic_bag_2 the same way (p1: bag_1 flat goal passed all its checks, but bag_2, still placed by a pose on its tilted
# start shape, jolted 3 m/s in the drape and left the region).
# usage (isaac python): mk_5c4a_flatgoal_1ak.py BUNDLE_USD GOAL_IN GOAL_OUT BAG:CX:CY [BAG:CX:CY ...]
import sys, json, numpy as np
from pxr import Usd, UsdGeom
usd, gin, gout = sys.argv[1], sys.argv[2], sys.argv[3]
st = Usd.Stage.Open(usd); g = json.load(open(gin))
for spec in sys.argv[4:]:
  bag, cx, cy = spec.split(":"); cx, cy = float(cx), float(cy)
  p = st.GetPrimAtPath("/root/Deformables/" + bag)
  R = np.array(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
  M = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); R = R @ M[:3, :3] + M[3, :3]
  ro = float(p.GetAttribute("physxCollision:restOffset").Get())
  c = (R.min(0) + R.max(0)) / 2
  G = R + np.array([cx - c[0], cy - c[1], (0.75 + ro + 0.0005) - R[:, 2].min()])
  g["poses"].pop(bag, None)
  g.setdefault("deformable_points", {})[bag] = {"frame": "world", "points": G.round(6).tolist(),
      "note_fixer1ak": "explicit flat goal shape: as-built rest shape, translated only (coordinator decision 3, 2026-11-14)"}
  print(bag, "goal box", G.min(0).round(4), G.max(0).round(4), "n", len(G))
json.dump(g, open(gout, "w"))
