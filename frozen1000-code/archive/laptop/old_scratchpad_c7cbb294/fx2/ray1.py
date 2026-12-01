"""ray1.py --bundle B --task T --info I --body PREFIX --pts x,y,z0,z1;... : PhysX vertical rays (down from z0 to z1) at points; reports first hit on BODY."""
import argparse, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--task", "--info", "--body", "--pts"): ap.add_argument(k, required=True)
a = ap.parse_args(); sys.path.insert(0, str(Path.home() / "rss/isaac_doab"))
import level1 as L1
app = L1.start_app(None)
import carb
from pxr import UsdUtils
from omni.physx import get_physx_simulation_interface, get_physx_scene_query_interface
import doab_eval as de
b = Path(a.bundle).resolve(); man, _c, info = de.eval_package(b, Path(a.task).resolve(), Path(a.info).resolve())
st = L1.open_stage(b / man["stage"], False); sim = get_physx_simulation_interface(); sim.attach_stage(UsdUtils.StageCache.Get().Insert(st).ToLongInt())
sim.simulate(1 / 240, 0); sim.fetch_results(); sq = get_physx_scene_query_interface()
for p in a.pts.split(";"):
    x, y, z0, z1 = map(float, p.split(",")); hits = []
    sq.raycast_all(carb.Float3(x, y, z0), carb.Float3(0, 0, -1), z0 - z1, lambda h: hits.append((h.distance, str(h.rigid_body), str(h.collision))) or True)
    hs = sorted(h for h in hits if h[1].startswith(a.body) or h[2].startswith(a.body))
    print("RAY", x, y, "hit z", round(z0 - hs[0][0], 4) if hs else None)
app.close()
