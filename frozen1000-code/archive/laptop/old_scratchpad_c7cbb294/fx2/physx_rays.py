"""physx_rays.py --bundle B --task T --info I --body PATH --out OUT : PhysX scene-query rays against one body's ACTUAL
(cooked) collision: vertical drops over a grid (top surface z) and horizontal rays +y/-y/+x/-x from the centre line
at several heights (inner wall faces). (fixer2)"""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--task", "--info", "--body", "--out"): ap.add_argument(k, required=True)
ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"))
a = ap.parse_args(); sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
import numpy as np, carb
from pxr import UsdUtils
from omni.physx import get_physx_simulation_interface, get_physx_scene_query_interface
import doab_eval as de
bundle = Path(a.bundle).resolve()
manifest, _c, info = de.eval_package(bundle, Path(a.task).resolve(), Path(a.info).resolve())
stage = L1.open_stage(bundle / manifest["stage"], False)
sim = get_physx_simulation_interface(); sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
sim.simulate(1 / 120, 0); sim.fetch_results()
sq = get_physx_scene_query_interface()
def ray(o, d, dist=1.0):
    hits = []
    def cb(h):
        hits.append((h.distance, h.rigid_body, h.collision)); return True
    sq.raycast_all(carb.Float3(*o), carb.Float3(*d), dist, cb)
    hits = sorted(h for h in hits if str(h[1]).startswith(a.body) or str(h[2]).startswith(a.body))
    return hits[0][0] if hits else None
out = {"floor": {}, "walls": {}}
for x in np.arange(-0.25, 0.251, 0.025):
    for y in np.arange(-0.21, 0.211, 0.025):
        d = ray((float(x), float(y), 0.6), (0, 0, -1.0))
        out["floor"][f"{x:.3f},{y:.3f}"] = None if d is None else round(0.6 - d, 4)
for z in (0.03, 0.08, 0.13, 0.18, 0.23):
    for x in np.arange(-0.2, 0.201, 0.05):
        for name, dvec in (("+y", (0, 1, 0)), ("-y", (0, -1, 0))):
            d = ray((float(x), 0.0, z), dvec, 0.5); out["walls"][f"{name} x={x:.2f} z={z:.2f}"] = None if d is None else round(d, 4)
    for y in np.arange(-0.15, 0.151, 0.05):
        for name, dvec in (("+x", (1, 0, 0)), ("-x", (-1, 0, 0))):
            d = ray((0.0, float(y), z), dvec, 0.5); out["walls"][f"{name} y={y:.2f} z={z:.2f}"] = None if d is None else round(d, 4)
Path(a.out).write_text(json.dumps(out, indent=1)); print("rays done"); app.close()
