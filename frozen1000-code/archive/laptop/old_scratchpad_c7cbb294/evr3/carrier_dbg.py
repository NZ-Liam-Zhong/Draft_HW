import sys, json
sys.path.insert(0, "/home/test/rss/isaac_doab_c6")
import level1
app = level1.start_app()
import numpy as np, doab_eval as de
from pathlib import Path
Z = Path("/home/test/rss/fixes2/holoassist__z095-july-11-22-marius_assemble")
b = Z / "staged/isaac"; man = json.loads((b / "manifest.json").read_text())
st = level1.open_stage(b / man["stage"], use_context=False)
info = de.load_twin_info(Path("/tmp/z095t/goal_fixer2/twin"), bundle=b)
sc = de.Scene(b, Path("/tmp/z095t/goal_fixer2/twin"), st, twin_info=info, physx=None, manifest=man)
g = json.loads((Z / "goal_fixer2.json").read_text())
gn = json.loads((Z / "goal_fixer2_nocarrier.json").read_text())
log = level1.apply_goal(st, man, {k: v for k, v in gn.items() if k != "_dir"}, sc)
for d in sc.mech.values():
    car = ((d.get("params") or {}).get("carrier") or {}).get("body")
    if not car: continue
    host, screw = d["bodies"][:2]
    mdir = "/root/Mechanisms/" + d["name"] + "/"
    out = {"name": d["name"], "fixer": [round(v, 4) for v in g["poses"].get(car, [None]*3)[:3]] if car in g["poses"] else None,
           "mine_now": [round(float(v), 4) for v in sc.usd_pose(car)[0]], "screw": [round(float(v), 4) for v in sc.usd_pose(screw)[0]],
           "host": [round(float(v), 4) for v in sc.usd_pose(host)[0]]}
    for jn, other in (("threaded_slide", host), ("threaded_turn", screw)):
        b0, f0, b1, f1 = level1._joint_frames(st, mdir + jn)
        fo, fc = (f0, f1) if b0 == other else (f1, f0)
        w = de.pose_mul(de.pose_mul(sc.usd_pose(other), fo), de.pose_inv(*fc))
        out[jn] = [round(float(v), 4) for v in w[0]]; out[jn + "_bodies"] = [b0, b1]
    print("CARDBG", json.dumps(out))
app.close()
