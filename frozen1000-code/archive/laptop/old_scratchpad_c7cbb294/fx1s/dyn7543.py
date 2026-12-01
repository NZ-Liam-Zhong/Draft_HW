import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "rss/isaac_doab"))
import level1 as L1
app = L1.start_app(None)
import numpy as np
from pxr import UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface
import doab_eval as de
D = Path(sys.argv[1]); bundle = D / "staged/isaac"; twin = D / "staged/twin"
manifest = json.loads((bundle / "manifest.json").read_text()); goal = json.loads((D / "goal_open/goal_open.json").read_text()); goal["_dir"] = str(D / "goal_open")
info = de.load_twin_info(twin, bundle=bundle)
stage = L1.open_stage(bundle / manifest["stage"], False)
pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
L1.apply_goal(stage, manifest, goal, pre)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
sc = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
d = sc.deformable_of("cardboard_box"); ix = {k: np.array(v) for k, v in manifest["particle_sets"]["cardboard_box"].items()}
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
for i in range(int(1.5 * hz) + 1):
    if i: sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i in (0, 1, 2, 5, 10, 20, 40, 80, 120, 180) or i == int(1.5 * hz):
        sc.on_step(t) if i else None
        P = sc.deform_points(d); print("T", round(t, 3), {k: np.round(P[v].mean(0), 3).tolist() for k, v in ix.items() if k in ("left_tip", "front_tip")}, flush=True)
app.close()
