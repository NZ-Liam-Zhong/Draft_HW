"""Caster rolling probe (fixer 7d): GX011415 bundle, wheel joint friction variants, caster frame motion 0.5->2.5 s.
usage: probe.py scene.usda VARIANT out.json ; VARIANT: asis | zero | coefload | effort | effort_only"""
import json, sys
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdPhysics, UsdUtils, Sdf
from omni.physx import get_physx_simulation_interface, get_physx_interface
usda, var, out = sys.argv[1:4]
stage = Usd.Stage.Open(usda)
FL = 0.001
edits = []
for p in stage.Traverse():
    if p.GetTypeName() != "PhysicsRevoluteJoint" or "_caster" not in p.GetName() or "axle" not in p.GetName():
        continue
    a = p.GetAttribute("physxJoint:jointFriction")
    if var == "zero":
        a.Set(0.0)
    elif var == "coefload":  # frictionloss / (wheel + quarter frame) weight
        a.Set(FL / ((0.18 + 0.65 / 4) * 9.81))
    elif var in ("effort", "effort_only"):
        p.ApplyAPI  # noqa
        p.AddAppliedSchema("PhysxJointAxisAPI:angular")
        p.CreateAttribute("physxJointAxis:angular:staticFrictionEffort", Sdf.ValueTypeNames.Float).Set(FL)
        p.CreateAttribute("physxJointAxis:angular:dynamicFrictionEffort", Sdf.ValueTypeNames.Float).Set(FL)
        if var == "effort_only":
            a.Set(0.0)
    edits.append(p.GetPath().pathString)
frames = [p.GetPath().pathString for p in stage.Traverse()
          if p.GetName().split("_")[-1] != "screw" and "caster" in p.GetName() and "wheel" not in p.GetName() and "axle" not in p.GetName() and p.HasAPI(UsdPhysics.RigidBodyAPI)]
sim, px = get_physx_simulation_interface(), get_physx_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
hz, t = 500, 0.0
rec = {f: [] for f in frames}
for i in range(int(2.5 * hz) + 1):
    if i:
        sim.simulate(1 / hz, t); sim.fetch_results(); t += 1 / hz
    if i % 50 == 0:
        for f in frames:
            g = px.get_rigidbody_transformation(f)
            rec[f].append([round(t, 3)] + (list(map(float, g["position"])) if g.get("ret_val") else [float("nan")]*3))
res = {"variant": var, "edited": len(edits), "frames": {}}
for f, r in rec.items():
    a = np.array(r); s = a[a[:, 0] >= 0.5 - 1e-9]; 
    res["frames"][f.split("/")[-1]] = {"move_0.5_2.5_mm": round(1000 * float(np.linalg.norm(s[-1, 1:] - s[0, 1:])), 2),
        "speed_last0.5s_mm_s": round(1000 * float(np.linalg.norm(a[-1, 1:] - a[-6, 1:])) / 0.5, 2),
        "start": [round(x, 4) for x in a[0, 1:]], "end": [round(x, 4) for x in a[-1, 1:]], "drop_z_mm": round(1000 * float(a[-1, 3] - a[0, 3]), 2)}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res))
app.close()
