"""Time series for rear_caster/conveyor_caster_2: frame x,z and relative wheel spin vs frame (rolling vs sliding)."""
import json, sys
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdUtils, Sdf
from omni.physx import get_physx_simulation_interface, get_physx_interface
usda, var, out = sys.argv[1:4]
stage = Usd.Stage.Open(usda)
for p in stage.Traverse():
    if p.GetTypeName() == "PhysicsRevoluteJoint" and "caster" in p.GetName() and "axle" in p.GetName():
        if var.startswith("effort"):
            p.AddAppliedSchema("PhysxJointAxisAPI:angular")
            for k in ("static", "dynamic"):
                p.CreateAttribute(f"physxJointAxis:angular:{k}FrictionEffort", Sdf.ValueTypeNames.Float).Set(float(var[6:] or 0.001))
            p.GetAttribute("physxJoint:jointFriction").Set(0.0)
sim, px = get_physx_simulation_interface(), get_physx_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
R = "/root/Robots/"
names = {"rear": R + "rear_caster_assembly/rear_caster", "conv2": R + "conveyor_caster_2_assembly/conveyor_caster_2"}
def q2m(q):  # xyzw
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
hz, t, rows = 500, 0.0, []
for i in range(int(3.0 * hz) + 1):
    if i:
        sim.simulate(1 / hz, t); sim.fetch_results(); t += 1 / hz
    if i % 50 == 0:
        row = {"t": round(t, 2)}
        for k, f in names.items():
            g = px.get_rigidbody_transformation(f); w = px.get_rigidbody_transformation(f + "_wheel_0_0")
            Rf, Rw = q2m(g["rotation"]), q2m(w["rotation"])
            Rr = Rf.T @ Rw
            ang = float(np.degrees(np.arccos(np.clip((np.trace(Rr) - 1) / 2, -1, 1))))
            row[k] = [round(1000 * g["position"][0], 2), round(1000 * g["position"][2], 2), round(ang, 2)]
        rows.append(row)
json.dump(rows, open(out, "w"))
for r in rows: print(r)
app.close()
