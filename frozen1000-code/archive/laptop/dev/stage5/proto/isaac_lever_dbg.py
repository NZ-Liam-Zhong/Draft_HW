import json, math, os, sys
from pathlib import Path
out = Path(sys.argv[1]).resolve()
manifest = json.loads((out / "manifest.json").read_text())
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
from omni.physx import get_physx_simulation_interface, get_physx_interface
from pxr import PhysicsSchemaTools, Usd, UsdUtils, UsdPhysics
sim = get_physx_simulation_interface(); px = get_physx_interface()
stage = Usd.Stage.Open(str(out / manifest["stage"]))
d = {m["name"]: m for m in manifest["mechanisms"]}["mains"]
lever = d["bodies"][1]; j = stage.GetPrimAtPath(d["params"]["joint"][0])
print("joint", j.GetTypeName(), {a.GetName(): a.Get() for a in j.GetAttributes() if a.HasAuthoredValue()})
lp = stage.GetPrimAtPath(lever); print("lever schemas", lp.GetAppliedSchemas(), {a.GetName(): a.Get() for a in lp.GetAttributes() if a.HasAuthoredValue()})
MODE = sys.argv[2]
if MODE == "nojoint":
    j.GetAttribute("physics:jointEnabled").Set(False)
if MODE == "nodrive":
    j.GetAttribute("drive:angular:physics:stiffness").Set(0.0)
if "scale" in MODE:
    f = float(MODE.split("scale")[1].split("_")[0])
    a = j.GetAttribute("drive:angular:physics:stiffness"); a.Set(a.Get() * f)
if "heavy" in MODE:
    from pxr import Gf
    lp.GetAttribute("physics:mass").Set(0.03); lp.GetAttribute("physics:diagonalInertia").Set(Gf.Vec3f(1.8e-7, 1.53e-6, 1.53e-6))
if "nolimit" in MODE:
    j.GetAttribute("physics:lowerLimit").Set(-90.0); j.GetAttribute("physics:upperLimit").Set(90.0)
if MODE == "lift":
    from pxr import Gf
    j.GetAttribute("physics:localPos0").Set(Gf.Vec3f(-0.2, 0.06, 0.125))
    lp.GetAttribute("xformOp:translate").Set(Gf.Vec3d(-0.2, 0.06, 0.137))
sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
li = PhysicsSchemaTools.sdfPathToInt(lever)
print([n for n in dir(sim) if "apply" in n or "wake" in n])
dt = 1 / 500.0; t = 0.0
for i in range(400):
    tf = px.get_rigidbody_transformation(lever); c = tf["position"]
    if i >= 100:
        F = 0.1 / 0.01 if i < 300 else -0.1 / 0.01
        if "torque" in MODE:
            sim.apply_torque(sid, li, (0.0, 0.1 if i < 300 else -0.1, 0.0))
        else:
            sim.apply_force_at_pos(sid, li, (0, 0, -F), (c[0] + 0.005, c[1], c[2]))
            sim.apply_force_at_pos(sid, li, (0, 0, F), (c[0] - 0.005, c[1], c[2]))
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i % 50 == 0:
        print(i, [round(v, 5) for v in tf["position"]], [round(v, 4) for v in tf["rotation"]])
sim.detach_stage(); app.close()
