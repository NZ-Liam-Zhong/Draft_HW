"""Regression case for exported passive joint springs (fixer 1z, 2026-11-14). A twin-local momentary button
(GX011187: prismatic 0..2.4 mm, mujoco:dof_passive_stiffness 600 N/m about springref 0) must stay up in Isaac with
nothing touching it; without the spring it sags to the 2.4 mm stop by ~0.08 s and reads "pressed" (> 1.6 mm).

    <isaac python> spring_button_test.py --bundle ISAAC_DIR --joints minute_button,start_button [--secs 1.0] [--press 1.6e-3]
Reports, per prismatic joint, the drive stiffness/target authored in the USD and the max travel from its start along the
joint axis (body1 relative to body0) over the run. pass = every joint's max travel < --press."""
import argparse, json, os, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--joints", required=True)
ap.add_argument("--secs", type=float, default=1.0); ap.add_argument("--press", type=float, default=1.6e-3)
a = ap.parse_args()
sys.path.insert(0, os.path.expanduser("~/rss/isaac_doab"))
import level1
app = level1.start_app()
import numpy as np
from pxr import Usd, UsdPhysics, UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface
bundle = Path(a.bundle).resolve()
manifest = json.loads((bundle / "manifest.json").read_text())
stage = level1.open_stage(bundle / manifest["stage"], use_context=False)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
SID = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
sim.attach_stage(SID)
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz
want = set(a.joints.split(","))
J = {}
for p in stage.Traverse():
    if p.IsA(UsdPhysics.PrismaticJoint) and p.GetName() in want:
        j = UsdPhysics.PrismaticJoint(p)
        b0, b1 = [str(r.GetTargets()[0]) for r in (j.GetBody0Rel(), j.GetBody1Rel())]
        ax = {"X": 0, "Y": 1, "Z": 2}[j.GetAxisAttr().Get()]
        lr0 = j.GetLocalRot0Attr().Get()
        drv = UsdPhysics.DriveAPI(p, "linear")
        J[p.GetName()] = {"path": str(p.GetPath()), "b0": b0, "b1": b1, "axis_index": ax,
                          "rot0": [lr0.GetImaginary()[0], lr0.GetImaginary()[1], lr0.GetImaginary()[2], lr0.GetReal()],
                          "stiffness": drv.GetStiffnessAttr().Get() if drv else None,
                          "target": drv.GetTargetPositionAttr().Get() if drv else None}
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def pose(path):
    g = physx.get_rigidbody_transformation(path)
    return np.array(g["position"], float), np.array(g["rotation"], float)
def travel(d):
    p0, q0 = pose(d["b0"]); p1, _ = pose(d["b1"])
    axis_w = qmat(q0) @ qmat(d["rot0"])[:, d["axis_index"]]
    return float((p1 - p0) @ axis_w)
sim.simulate(dt, 0.0); sim.fetch_results()
start = {n: travel(d) for n, d in J.items()}
mx = {n: 0.0 for n in J}; t = dt
for _ in range(int(a.secs * hz)):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    for n, d in J.items():
        mx[n] = max(mx[n], abs(travel(d) - start[n]))
out = {n: {"stiffness": J[n]["stiffness"], "target": J[n]["target"], "max_travel_mm": round(1e3 * mx[n], 3),
           "pressed": mx[n] >= a.press} for n in J}
ok = bool(J) and set(J) == want and not any(v["pressed"] for v in out.values())
print("SPRING_BUTTON_TEST", json.dumps({"pass": ok, "found": sorted(J), "joints": out}), flush=True)
app.close()
