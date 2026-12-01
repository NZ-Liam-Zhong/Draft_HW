"""towelray.py --bundle B --task T --info I : where is the towel's cooked collider (PhysX rays) and its PhysX body pose (fixer2h)"""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--task", "--info"): ap.add_argument(k, required=True)
ap.add_argument("--body", default="/World/asset_0006"); ap.add_argument("--goal", default=None); ap.add_argument("--steps", type=int, default=1); ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"))
a = ap.parse_args(); sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
import numpy as np, carb
from pxr import UsdUtils, UsdGeom
from omni.physx import get_physx_simulation_interface, get_physx_scene_query_interface, get_physx_interface
import doab_eval as de
bundle = Path(a.bundle).resolve()
manifest, _c, info = de.eval_package(bundle, Path(a.task).resolve(), Path(a.info).resolve())
stage = L1.open_stage(bundle / manifest["stage"], False)
if a.goal:
    pre = de.Scene(bundle, bundle, stage, twin_info=info, physx=None, manifest=manifest)
    print("USD after Scene()", UsdGeom.Xformable(stage.GetPrimAtPath(a.body)).ComputeLocalToWorldTransform(0).ExtractTranslation())
    lg = L1.apply_goal(stage, manifest, json.loads(Path(a.goal).read_text()), pre); print("goal log", lg.get("poses"))
    print("ops", [(o.GetOpName(), o.Get()) for o in UsdGeom.Xformable(stage.GetPrimAtPath(a.body)).GetOrderedXformOps()])
print("USD world", UsdGeom.Xformable(stage.GetPrimAtPath(a.body)).ComputeLocalToWorldTransform(0).ExtractTranslation())
sim = get_physx_simulation_interface(); sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
px = get_physx_interface()
print("physx before step", px.get_rigidbody_transformation(a.body))
for k in range(a.steps):
    sim.simulate(1 / 120, k / 120); sim.fetch_results()
    if k in (0, 1, 10, 60, 119, 239): print("step", k, px.get_rigidbody_transformation(a.body)["position"], px.get_rigidbody_transformation("/World/asset_0000/authored/base_link")["position"])
print("physx after step", px.get_rigidbody_transformation(a.body))
print("USD world after", UsdGeom.Xformable(stage.GetPrimAtPath(a.body)).ComputeLocalToWorldTransform(0).ExtractTranslation())
sq = get_physx_scene_query_interface()
row = []
for x in np.arange(-0.45, 0.25, 0.025):
    hits = []
    def cb(h):
        hits.append((round(h.distance, 4), str(h.collision))); return True
    sq.raycast_all(carb.Float3(float(x), -0.32, 1.2), carb.Float3(0, 0, -1.0), 1.0, cb)
    t = sorted(h for h in hits if h[1].startswith(a.body))
    row.append("%.3f:%s" % (x, ("%.3f" % (1.2 - t[0][0])) if t else "-"))
print("towel top z along y=-0.32:", " ".join(row))
app.close()
