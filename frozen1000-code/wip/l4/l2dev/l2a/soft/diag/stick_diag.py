"""l2a diag: settle a bundle 3 s with the level-2 mech runtime; report rigid poses + deformable bboxes + stick reports.
    <isaac python> stick_diag.py --bundle B --rt <level2 dir> --out o.json --rigid a,b --sheets s1,s2"""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--rt", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--rigid", default=""); ap.add_argument("--sheets", default=""); ap.add_argument("--settle", type=float, default=3.0)
a = ap.parse_args()
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdGeom, UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface
sys.path.insert(0, a.rt)
import mech_runtime
bundle = Path(a.bundle).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
physx, sim = get_physx_interface(), get_physx_simulation_interface()
rt = mech_runtime.MechanismRuntime(stage, manifest, physx, None, bundle)
cache = UsdUtils.StageCache.Get(); sid = cache.Insert(stage).ToLongInt(); sim.attach_stage(sid)
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz
def snap(t):
    out = {"t": round(t, 3), "rigid": {}, "sheets": {}, "sticks": {k: v.report() for k, v in rt.sticks.items()}}
    for b in filter(None, a.rigid.split(",")):
        g = physx.get_rigidbody_transformation(b)
        out["rigid"][b] = [round(float(x), 4) for x in g["position"]] if g and g.get("ret_val") else None
    for s in filter(None, a.sheets.split(",")):
        sp = stage.GetPrimAtPath(s)
        M = UsdGeom.Xformable(sp).ComputeLocalToWorldTransform(0)
        Mn = np.array([[M[i][j] for j in range(4)] for i in range(4)])
        P = np.asarray(sp.GetAttribute("points").Get(), float) @ Mn[:3, :3] + Mn[3, :3]
        out["sheets"][s] = {"n": len(P), "lo": P.min(0).round(4).tolist(), "hi": P.max(0).round(4).tolist(),
                            "z_mean": round(float(P[:, 2].mean()), 4)}
    return out
res = {"unsupported": rt.unsupported, "samples": []}
t = 0.0
res["samples"].append(snap(t))
n = int(a.settle * hz)
for i in range(n):
    sim.simulate(dt, t); sim.fetch_results(); t += dt; rt.step(t)
    if (i + 1) % int(hz) == 0:
        res["samples"].append(snap(t))
Path(a.out).write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res["samples"][-1])[:3000])
app.close()
