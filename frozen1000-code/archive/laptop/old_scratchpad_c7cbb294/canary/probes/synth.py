# synth.py <case> <breakForce> : minimal PhysX GPU-TGS stage, does a 0.55 kg body hung on a breakable FixedJoint break?
# cases: free_on_link (free body welded to a fixed-base articulation's root link), link_on_link (child link on a
# vertical prismatic, welded to the root), free_on_free (free body welded to a free 75 kg body resting on the ground),
# free_on_world, free_on_floatlink (free body on the root link of a floating-base articulation resting on the ground)
import sys
case, bf = sys.argv[1], float(sys.argv[2])
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Usd, UsdGeom, UsdPhysics, UsdUtils, Gf, Sdf
physx, sim = get_physx_interface(), get_physx_simulation_interface()
st = Usd.Stage.CreateInMemory(); UsdGeom.SetStageUpAxis(st, "Z"); UsdGeom.SetStageMetersPerUnit(st, 1)
sc = UsdPhysics.Scene.Define(st, "/World/scene"); p = sc.GetPrim()
sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(9.81)
p.AddAppliedSchema("PhysxSceneAPI")
p.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(True)
p.CreateAttribute("physxScene:broadphaseType", Sdf.ValueTypeNames.Token).Set("GPU")
p.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token).Set("TGS")
p.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(500)
def body(path, pos, mass, collide=False):
    x = UsdGeom.Xform.Define(st, path); x.AddTranslateOp().Set(Gf.Vec3d(*pos))
    UsdPhysics.RigidBodyAPI.Apply(x.GetPrim()); m = UsdPhysics.MassAPI.Apply(x.GetPrim()); m.CreateMassAttr(mass)
    m.CreateDiagonalInertiaAttr(Gf.Vec3f(0.01, 0.01, 0.01))
    if collide:
        c = UsdGeom.Cube.Define(st, path + "/c"); c.CreateSizeAttr(0.2); UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    return path
def fixed(path, b0, b1, pos0, breakf=None):
    j = UsdPhysics.FixedJoint.Define(st, path)
    if b0: j.CreateBody0Rel().SetTargets([Sdf.Path(b0)])
    j.CreateBody1Rel().SetTargets([Sdf.Path(b1)])
    j.CreateLocalPos0Attr(Gf.Vec3f(*pos0)); j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    if breakf is not None:
        j.CreateExcludeFromArticulationAttr(True); j.CreateBreakForceAttr(breakf)
    return j
if case.startswith("free_on_floatlink") or case in ("free_on_free",):
    g = UsdGeom.Cube.Define(st, "/World/ground"); g.CreateSizeAttr(1); g.AddTranslateOp().Set(Gf.Vec3d(0, 0, -0.5)); g.AddScaleOp().Set(Gf.Vec3f(4, 4, 1))
    UsdPhysics.CollisionAPI.Apply(g.GetPrim())
if case in ("free_on_link", "link_on_link", "free_on_floatlink"):
    art = UsdGeom.Xform.Define(st, "/World/art"); UsdPhysics.ArticulationRootAPI.Apply(art.GetPrim())
    A = body("/World/art/A", (0, 0, 0.1), 75.0, collide=True)
    if case != "free_on_floatlink":
        fixed("/World/art/base", None, A, (0, 0, 0.1))
    if case == "link_on_link":
        B = body("/World/art/B", (0, 0, 0.8), 0.55)
        pj = UsdPhysics.PrismaticJoint.Define(st, "/World/art/slide"); pj.CreateAxisAttr("Z")
        pj.CreateBody0Rel().SetTargets([Sdf.Path(A)]); pj.CreateBody1Rel().SetTargets([Sdf.Path(B)])
        pj.CreateLocalPos0Attr(Gf.Vec3f(0, 0, 0.7)); pj.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    else:
        B = body("/World/B", (0, 0, 0.8), 0.55)
    fixed("/World/weld", A, B, (0, 0, 0.7), bf)
elif case == "free_on_free":
    A = body("/World/A", (0, 0, 0.1), 75.0, collide=True); B = body("/World/B", (0, 0, 0.8), 0.55)
    fixed("/World/weld", A, B, (0, 0, 0.7), bf)
elif case == "free_on_world":
    B = body("/World/B", (0, 0, 0.8), 0.55); fixed("/World/weld", None, B, (0, 0, 0.8), bf)
sid = UsdUtils.StageCache.Get().Insert(st).ToLongInt(); sim.attach_stage(sid)
t = 0; z0 = None
for k in range(500):
    sim.simulate(0.002, t); sim.fetch_results(); t += 0.002
    z = physx.get_rigidbody_transformation(B)["position"][2]
    z0 = z if z0 is None else z0
print("RESULT", case, bf, "BROKE" if z < 0.79 else "HELD", round(z, 4), flush=True)
app.close()
