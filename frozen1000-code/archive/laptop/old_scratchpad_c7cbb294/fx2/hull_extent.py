"""hull_extent.py --bundle B --task T --info I --body PATH [--body ...] : PhysX rays at a body's cooked collision along its
local +-x/+-y/+-z through its origin (and 4 offset lines each): actual collision half extents vs mesh bbox. (fixer2)"""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--task", "--info"): ap.add_argument(k, required=True)
ap.add_argument("--body", action="append", required=True); ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab"))
a = ap.parse_args(); sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
import numpy as np, carb
from pxr import UsdUtils
from omni.physx import get_physx_simulation_interface, get_physx_scene_query_interface, get_physx_interface
import doab_eval as de
from scipy.spatial.transform import Rotation as R
bundle = Path(a.bundle).resolve()
manifest, _c, info = de.eval_package(bundle, Path(a.task).resolve(), Path(a.info).resolve())
stage = L1.open_stage(bundle / manifest["stage"], False)
sim = get_physx_simulation_interface(); sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
sim.simulate(1 / 240, 0); sim.fetch_results(); sq = get_physx_scene_query_interface(); px = get_physx_interface()
for body in a.body:
    g = px.get_rigidbody_transformation(body); p = np.array(g["position"]); M = R.from_quat(g["rotation"]).as_matrix()
    res = {}
    for ai, an in enumerate("xyz"):
        for sgn in (1, -1):
            d = sgn * M[:, ai]; vals = []
            others = [i for i in range(3) if i != ai]
            for o1 in (-0.01, 0.0, 0.01):
                for o2 in (-0.01, 0.0, 0.01):
                    o = p + d * 0.5 + M[:, others[0]] * o1 + M[:, others[1]] * o2
                    hits = []
                    sq.raycast_all(carb.Float3(*map(float, o)), carb.Float3(*map(float, -d)), 0.5, lambda h: hits.append((h.distance, str(h.rigid_body))) or True)
                    hs = sorted(h[0] for h in hits if h[1] == body)
                    vals.append(round(0.5 - hs[0], 4) if hs else None)
            res[("+" if sgn > 0 else "-") + an] = vals
    print(body, json.dumps(res))
app.close()
