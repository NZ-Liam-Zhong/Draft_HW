"""pull_test.py out.json [B=1.5] [iters=16] [anchor=world|free] [fmax=4.5] [secs=1.5] [mass=0.002]
Two seal strips (as the exporter writes them) joined by a FixedJoint breakForce=B; the top one pulled along +z by a
force ramped 0 -> fmax (anchor=free: the bottom one pulled the other way too). Reports the force at separation."""
import sys, os, json, math
args = dict(a.split("=", 1) for a in sys.argv[2:])
B = float(args.get("B", 1.5)); iters = int(args.get("iters", 16)); anchor = args.get("anchor", "world")
fmax = float(args.get("fmax", 3 * B)); secs = float(args.get("secs", 1.5)); mass = float(args.get("mass", 0.002))
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
_vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
if _vis: os.environ["CUDA_VISIBLE_DEVICES"] = _vis[0]
from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "active_cuda_gpus": [0], "physics_gpu": 0, "multi_gpu": False})
from pxr import Usd, UsdGeom, UsdPhysics, Sdf, Gf, UsdUtils
from omni.physx import get_physx_interface, get_physx_simulation_interface
import carb
st = Usd.Stage.CreateInMemory(); UsdGeom.SetStageUpAxis(st, "Z"); UsdGeom.SetStageMetersPerUnit(st, 1.0)
sc = UsdPhysics.Scene.Define(st, "/PhysicsScene"); p = sc.GetPrim()
sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(9.81)
p.AddAppliedSchema("PhysxSceneAPI")
for k, t, v in (("broadphaseType", Sdf.ValueTypeNames.Token, "GPU"), ("enableGPUDynamics", Sdf.ValueTypeNames.Bool, True),
                ("solverType", Sdf.ValueTypeNames.Token, "TGS"), ("timeStepsPerSecond", Sdf.ValueTypeNames.UInt, 500),
                ("enableCCD", Sdf.ValueTypeNames.Bool, False)):
    p.CreateAttribute("physxScene:" + k, t).Set(v)
def strip(path, z):
    xf = UsdGeom.Xform.Define(st, path); xf.AddTranslateOp().Set(Gf.Vec3d(0, 0, z)); pr = xf.GetPrim()
    UsdPhysics.RigidBodyAPI.Apply(pr); UsdPhysics.MassAPI.Apply(pr).CreateMassAttr(mass)
    pr.AddAppliedSchema("PhysxRigidBodyAPI")
    pr.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(iters)
    c = UsdGeom.Cube.Define(st, path + "/collider"); c.CreateSizeAttr(2.0); c.AddScaleOp().Set(Gf.Vec3f(.008, .015, .00075))
    UsdPhysics.CollisionAPI.Apply(c.GetPrim()); return pr
bot = strip("/W/bottom", 0.5); top = strip("/W/top", 0.505); probe = strip("/W/probe", 0.8)
def force_api(pr):
    pr.AddAppliedSchema("PhysxForceAPI")
    pr.CreateAttribute("physxForce:forceEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    pr.CreateAttribute("physxForce:worldFrameEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    pr.CreateAttribute("physxForce:mode", Sdf.ValueTypeNames.Token).Set("force")
    a = pr.CreateAttribute("physxForce:force", Sdf.ValueTypeNames.Float3); a.Set(Gf.Vec3f(0, 0, 0)); return a
F_top, F_bot, F_probe = force_api(top), force_api(bot), force_api(probe)
UsdPhysics.FilteredPairsAPI.Apply(top).CreateFilteredPairsRel().AddTarget(Sdf.Path("/W/bottom"))
def fixed(path, b0, b1, p0, brk=None):
    j = UsdPhysics.FixedJoint.Define(st, path); j.CreateExcludeFromArticulationAttr(True)
    if b0: j.CreateBody0Rel().SetTargets([Sdf.Path(b0)])
    j.CreateBody1Rel().SetTargets([Sdf.Path(b1)])
    j.CreateLocalPos0Attr(Gf.Vec3f(*p0)); j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    if brk is not None: j.CreateBreakForceAttr(brk)
if anchor == "world":
    fixed("/W/anchor", None, "/W/bottom", (0, 0, 0.5))
def d6(path, b0, b1, p0, brk, k, c):
    j = UsdPhysics.Joint.Define(st, path); j.CreateExcludeFromArticulationAttr(True)
    j.CreateBody0Rel().SetTargets([Sdf.Path(b0)]); j.CreateBody1Rel().SetTargets([Sdf.Path(b1)])
    j.CreateLocalPos0Attr(Gf.Vec3f(*p0)); j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    j.CreateBreakForceAttr(brk); pr = j.GetPrim()
    for ax in ("rotX", "rotY", "rotZ"):
        lim = UsdPhysics.LimitAPI.Apply(pr, ax); lim.CreateLowAttr(1.0); lim.CreateHighAttr(-1.0)  # locked
    for ax in ("transX", "transY", "transZ"):
        dr = UsdPhysics.DriveAPI.Apply(pr, ax); dr.CreateTypeAttr("force"); dr.CreateStiffnessAttr(k)
        dr.CreateDampingAttr(c); dr.CreateTargetPositionAttr(0.0); dr.CreateMaxForceAttr(3.0e38)
def d6soft(path, b0, b1, p0, brk, k, c):
    j = UsdPhysics.Joint.Define(st, path); j.CreateExcludeFromArticulationAttr(True)
    j.CreateBody0Rel().SetTargets([Sdf.Path(b0)]); j.CreateBody1Rel().SetTargets([Sdf.Path(b1)])
    j.CreateLocalPos0Attr(Gf.Vec3f(*p0)); j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    j.CreateBreakForceAttr(brk); pr = j.GetPrim()
    for ax in ("rotX", "rotY", "rotZ"):
        lim = UsdPhysics.LimitAPI.Apply(pr, ax); lim.CreateLowAttr(1.0); lim.CreateHighAttr(-1.0)
    for ax in ("transX", "transY", "transZ"):
        lim = UsdPhysics.LimitAPI.Apply(pr, ax); lim.CreateLowAttr(0.0); lim.CreateHighAttr(0.0)
        pr.AddAppliedSchema(f"PhysxLimitAPI:{ax}")
        pr.CreateAttribute(f"physxLimit:{ax}:stiffness", Sdf.ValueTypeNames.Float).Set(k)
        pr.CreateAttribute(f"physxLimit:{ax}:damping", Sdf.ValueTypeNames.Float).Set(c)
if args.get("joint") == "d6soft":
    d6soft("/W/closed", "/W/bottom", "/W/top", (0, 0, 0.005), B, float(args.get("k", 3000)), float(args.get("c", 5)))
elif args.get("joint", "fixed") == "d6":
    d6("/W/closed", "/W/bottom", "/W/top", (0, 0, 0.005), B, float(args.get("k", 3000)), float(args.get("c", 5)))
else:
    fixed("/W/closed", "/W/bottom", "/W/top", (0, 0, 0.005), B)
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sid = UsdUtils.StageCache.Get().Insert(st).ToLongInt(); sim.attach_stage(sid)
hz = 500; dt = 1.0 / hz; n = int(secs * hz); t = 0.0; res = {"args": args, "broke_at_force_n": None}
def pos(b):
    g = physx.get_rigidbody_transformation(b); return list(g["position"])
for i in range(n):
    f = fmax * i / n
    F_top.Set(Gf.Vec3f(0, 0, f)); F_probe.Set(Gf.Vec3f(0, 0, f))
    if anchor == "free":
        F_bot.Set(Gf.Vec3f(0, 0, -f))
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    gap = pos("/W/top")[2] - pos("/W/bottom")[2] - 0.005
    if i == int(n * B / fmax * 0.6): res["gap_at_0.6B_mm"] = round(gap * 1e3, 4)
    if res["broke_at_force_n"] is None and gap > float(args.get("sep", 5e-4)):
        res["broke_at_force_n"] = round(f, 4); res["step"] = i
        res["ratio_to_B"] = round(f / B, 3)
res["final_gap_m"] = gap
# probe: free strip, same force, gravity on: z(T) - z0 = sum over steps (implicit Euler) -> compare with expected
v = 0.0; z = 0.0
for i in range(n):
    v += (fmax * i / n / mass - 9.81) * dt; z += v * dt
res["probe_dz_m"] = pos("/W/probe")[2] - 0.8; res["probe_expected_dz_m"] = z
print("PULL", json.dumps(res)); open(sys.argv[1], "w").write(json.dumps(res))
app.close()
