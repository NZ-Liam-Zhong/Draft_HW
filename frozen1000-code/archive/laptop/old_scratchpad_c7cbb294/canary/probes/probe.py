# probe.py <out_dir> <variant> : step the exported stage in PhysX and print chosen bodies' poses over time
import json, sys, os
from pathlib import Path
out = Path(sys.argv[1]); variant = sys.argv[2] if len(sys.argv) > 2 else "none"
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Usd, UsdUtils, UsdPhysics, Sdf
physx, sim = get_physx_interface(), get_physx_simulation_interface()
man = json.loads((out / "manifest.json").read_text())
stage = Usd.Stage.Open(str(out / man["stage"]))
seats = [f"/root/Mechanisms/{n}/snapped_0" for n in ("old_black_seat",)]
if variant == "nobreak":
    for j in seats: stage.GetPrimAtPath(j).GetAttribute("physics:breakForce").Clear()
if variant.startswith("bf="):
    for j in seats: stage.GetPrimAtPath(j).GetAttribute("physics:breakForce").Set(float(variant[3:]))
if variant.startswith("world"):
    from pxr import UsdPhysics as UP
    for j in seats:
        jj = UP.FixedJoint(stage.GetPrimAtPath(j)); jj.GetBody0Rel().ClearTargets(True)
        if variant == "world_bf100": jj.GetBreakForceAttr().Set(100.0)
if "chassisnograv" in variant:
    pr = stage.GetPrimAtPath("/root/Robots/Asset/chassis"); pr.AddAppliedSchema("PhysxRigidBodyAPI")
    pr.CreateAttribute("physxRigidBody:disableGravity", Sdf.ValueTypeNames.Bool).Set(True)
if "swap" in variant:
    for j in seats:
        jj = UsdPhysics.FixedJoint(stage.GetPrimAtPath(j))
        b0, b1 = jj.GetBody0Rel().GetTargets(), jj.GetBody1Rel().GetTargets()
        p0, r0, p1, r1 = jj.GetLocalPos0Attr().Get(), jj.GetLocalRot0Attr().Get(), jj.GetLocalPos1Attr().Get(), jj.GetLocalRot1Attr().Get()
        jj.GetBody0Rel().SetTargets(b1); jj.GetBody1Rel().SetTargets(b0)
        jj.GetLocalPos0Attr().Set(p1); jj.GetLocalRot0Attr().Set(r1); jj.GetLocalPos1Attr().Set(p0); jj.GetLocalRot1Attr().Set(r0)
if "nogravall" in variant:
    sc = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
    UsdPhysics.Scene(sc).GetGravityMagnitudeAttr().Set(0.0)
if "cpu" in variant:
    sc = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
    sc.GetAttribute("physxScene:enableGPUDynamics").Set(False); sc.GetAttribute("physxScene:broadphaseType").Set("MBP")
if "pgs" in variant:
    sc = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
    sc.GetAttribute("physxScene:solverType").Set("PGS")
import re as _re
_m = _re.search(r"artit(\d+)", variant)
if _m:
    stage.GetPrimAtPath("/root/Robots/Asset").CreateAttribute("physxArticulation:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(int(_m.group(1)))
_m = _re.search(r"bodyit(\d+)", variant)
if _m:
    pr = stage.GetPrimAtPath("/root/Objects/bottle"); pr.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(int(_m.group(1)))
_m = _re.search(r"_bf(\d+)", variant)
if _m:
    for j in seats: stage.GetPrimAtPath(j).GetAttribute("physics:breakForce").Set(float(_m.group(1)))
_m = _re.search(r"mass([\d.]+)", variant)
if _m:
    stage.GetPrimAtPath("/root/Objects/bottle").GetAttribute("physics:mass").Set(float(_m.group(1)))
if variant == "nojoint":
    for j in seats: stage.GetPrimAtPath(j).GetAttribute("physics:jointEnabled").Set(False)
if variant == "nocollide":
    for p in stage.Traverse():
        if str(p.GetPath()).startswith("/root/Objects/bottle/") and p.HasAPI(UsdPhysics.CollisionAPI):
            p.GetAttribute("physics:collisionEnabled").Set(False) if p.GetAttribute("physics:collisionEnabled") else p.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool).Set(False)
sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
hz = float(man.get("physics_hz") or 120); dt = 1 / hz; t = 0
names = ["/root/Objects/bottle", "/root/Robots/Asset/chassis", "/root/Robots/Asset/toner_cover"]
def show(k):
    s = []
    for n in names:
        g = physx.get_rigidbody_transformation(n)
        s.append(n.split('/')[-1] + " " + " ".join(f"{v:.4f}" for v in list(g["position"]) + list(g["rotation"])))
    print("STEP", k, " | ".join(s), flush=True)
show(0)
first = None; z0 = physx.get_rigidbody_transformation(names[0])["position"][2]
for k in range(1, int(1.5 * hz) + 1):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    g = physx.get_rigidbody_transformation(names[0])["position"]
    if first is None and abs(g[2] - z0) > 5e-5: first = k; print("BROKE_AT", k, flush=True)
    if k in (int(1.5*hz),): show(k)
app.close()
