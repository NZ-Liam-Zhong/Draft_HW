"""e77b_goal.py STAGED OUT.json [variant] : goal for e77b (fixer2k). Parts on edge with the pile discs' own row axis (asset_0009 comps,
thin axis world (0.01, 0.995, 0.0995): the bin floor slopes ~6 deg along the row), stacked from the -y wall at 17.6 mm pitch
(17.3 mm parts). C5 x = 0.168 (compartment centre), z follows the pile's slope. C4: two parts in the 44 mm -y gap beside the
three standing pile discs, above the fallen pile disc."""
import json, sys
import numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); var = sys.argv[3] if len(sys.argv) > 3 else "a"
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = {c["pred_args"][0]: np.array(c["args"]["local_axis"]) for c in tr["success"]["checks"] if c["measure"] == "upright"}
n = np.array([0.01, 0.995, 0.0995]); n /= np.linalg.norm(n)
def quat_from_to(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); w = 1 + a @ b
    q = np.array([*v, w]); return (q / np.linalg.norm(q)).tolist()
zf = lambda y: 0.509 + (y + 0.214) * (0.012 / 0.081)
P = {}
ys5 = [-0.2155 + 0.0176 * k for k in range(5)]
for k, nm in enumerate(["part_3", "part_4", "part_5", "part_6", "part_7"]):
    y = ys5[k]; P[nm] = [0.168, round(y, 4), round(zf(y) + 0.002, 4)] + [round(x, 6) for x in quat_from_to(la[nm], n)]
c4 = {"a": ([-0.1880, -0.2056], 0.022), "b": ([-0.1880, -0.2056], 0.012)}[var]
for nm, y in zip(["part_1", "part_2"], c4[0]):
    P[nm] = [0.090, y, round(zf(y) + c4[1], 4)] + [round(x, 6) for x in quat_from_to(la[nm], n)]
json.dump({"poses": P, "joints": {}, "mechanisms": {}}, open(sys.argv[2], "w"), indent=1); print(json.dumps(P))
