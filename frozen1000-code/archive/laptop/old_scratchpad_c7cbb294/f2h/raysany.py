"""raysgrid.py --bundle B --task T --info I --body PATH --x0 --x1 --y0 --y1 --z0 [--step] : top-hit z of PATH's cooked collider on a grid (fixer2h)"""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--task", "--info", "--body"): ap.add_argument(k, required=True)
for k in ("--x0", "--x1", "--y0", "--y1", "--z0"): ap.add_argument(k, type=float, required=True)
ap.add_argument("--step", type=float, default=0.01); ap.add_argument("--out", default=None); ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"))
a = ap.parse_args(); sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
import numpy as np, carb
from pxr import UsdUtils
from omni.physx import get_physx_simulation_interface, get_physx_scene_query_interface, get_physx_interface
import doab_eval as de
bundle = Path(a.bundle).resolve()
manifest, _c, info = de.eval_package(bundle, Path(a.task).resolve(), Path(a.info).resolve())
stage = L1.open_stage(bundle / manifest["stage"], False)
sim = get_physx_simulation_interface(); sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
sim.simulate(1 / 120, 0); sim.fetch_results(); sq = get_physx_scene_query_interface()
print("physx pose", get_physx_interface().get_rigidbody_transformation(a.body))
G = {}
for y in np.arange(a.y0, a.y1 + 1e-9, a.step):
    row = []
    for x in np.arange(a.x0, a.x1 + 1e-9, a.step):
        hits = []
        def cb(h):
            hits.append((h.distance, str(h.collision))); return True
        sq.raycast_all(carb.Float3(float(x), float(y), a.z0), carb.Float3(0, 0, -1.0), 2.0, cb)
        hits.sort(); first = hits[0] if hits else None
        z = round(a.z0 - first[0], 4) if first and any(first[1].startswith(b) for b in a.body.split(",")) else None
        G[f"{x:.3f},{y:.3f}"] = [z, first[1] if first else None]; row.append("%5.0f" % (1000 * z) if z is not None else "    .")
    print("y=%.3f" % y, " ".join(row))
if a.out: Path(a.out).write_text(json.dumps(G))
app.close()
