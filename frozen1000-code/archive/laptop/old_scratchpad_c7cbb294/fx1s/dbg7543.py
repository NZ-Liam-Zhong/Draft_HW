import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "rss/isaac_doab"))
import level1 as L1
app = L1.start_app(None)
import numpy as np
import doab_eval as de
D = Path(sys.argv[1]); bundle = D / "staged/isaac"; twin = D / "staged/twin"
manifest = json.loads((bundle / "manifest.json").read_text()); goal = json.loads((D / "goal_open/goal_open.json").read_text()); goal["_dir"] = str(D / "goal_open")
info = de.load_twin_info(twin, bundle=bundle)
stage = L1.open_stage(bundle / manifest["stage"], False)
pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
print("APPLIED", json.dumps(L1.apply_goal(stage, manifest, goal, pre))[:400])
task = json.loads((twin / "task.json").read_text())
d = pre.deformable_of("cardboard_box"); print("DEF PRIM", d)
P = pre.deform_points(d); ix = pre._particle_set("cardboard_box", {"particle_set": "left_tip"}, ("particle_set",)); print("LEFT_TIP mean", np.round(P[ix].mean(0), 3), "n", len(ix))
for c in task["success"]["checks"][6:]:
    try:
        r = pre.measure(c)
    except Exception as ex:
        import traceback; print("MEASERR", traceback.format_exc()[-800:].replace(chr(10)," | ")); continue
    print("MEAS", c["args"].get("particle_set"), r.get("value"), json.dumps(r.get("detail"))[:300])
app.close()
