import sys, json
from pathlib import Path
sys.path.insert(0, str(Path.home()/"rss/isaac_doab"))
import level1 as L1
app = L1.start_app(0)
import numpy as np, doab_eval as de
b = Path("bundle").resolve(); tw = Path(sys.argv[1]).resolve(); sd = Path("startdir")
m = json.loads((b/"manifest.json").read_text())
st = L1.open_stage(b/"scene.usda", use_context=False)
sc = de.Scene(b, tw, st, twin_info=de.load_twin_info(tw, bundle=b), physx=None, manifest=m)
name, pp = next(iter(sc.deformables.items()))
W = sc.deform_points(pp) + np.array([0, 0, 0.002])  # lift film 2 mm (test only)
nm = name.rsplit("/", 1)[-1]
np.save(sd/f"{nm}_points.npy", W)
# deformable_points keys: the name the goal uses -> try the short name
json.dump({"poses": {}, "deformable_points": {nm: {"file": f"{nm}_points.npy", "frame": "world", "n": len(W)}}, "_isaac_pack": {"gate": True}}, open(sd/"goal.json", "w"))
r = sorted(sc.rigid)[0]; p, q = sc.usd_pose(r)
json.dump({"frame": "world", "quat_order": "wxyz", "bodies": {r: {"path": r, "pos": [float(x) for x in p], "quat": [float(q[3]), float(q[0]), float(q[1]), float(q[2])]}}, "other_moved_bodies": {}, "source": "TEST synthetic"}, open(sd/"start_poses.json", "w"))
print("MK", name, nm, len(W), r, flush=True)
app.close()
