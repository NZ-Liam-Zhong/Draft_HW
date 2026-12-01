"""Minimal repro: drop one rigid wallet onto one PhysX surface-deformable sleeve (cb12f671 bundle COPY).

Usage: OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python repro_drop.py <scene.usda> <variant>[,<variant>...] [seconds]
Variants (combinable):
  base        exported setup untouched
  noguide     remove purpose="guide" from the wallet collider
  co2mm       PhysxCollisionAPI on the wallet collider, contactOffset 0.002 (restOffset 0)
  iters16     solver position iterations 16 / velocity 4 on the wallet body
  nodepen     remove maxDepenetrationVelocity 0.05 cap
  pad         drop a harness-style finger-pad box (built like isaac_doab gripper.py) on the sleeve instead (wallet sent away)
  padcap      with pad: give the pad the exporter's maxDepenetrationVelocity 0.05
  dep<V>      wallet maxDepenetrationVelocity = V m/s
  bagco<N>    sleeve contactOffset = N mm
  thick<N>    sleeve surfaceThickness = N mm
  rest        nothing dropped: wallet left in place; only measures drift of the rest of the scene
Everything is done in memory; the scene file is never saved.
"""
import json, math, os, sys

scene, variants = sys.argv[1], set(sys.argv[2].split(","))
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Gf, Usd, UsdGeom, UsdPhysics, UsdUtils, PhysxSchema, Sdf

stage = Usd.Stage.Open(scene)
BAG, W = "/root/Deformables/packaging_bag_01", "/root/Objects/wallet_01"
keep_all = "full" in variants
if not keep_all:
    for p in list(stage.GetPrimAtPath("/root/Objects").GetChildren()):
        if str(p.GetPath()) != W:
            p.SetActive(False)
    for p in list(stage.GetPrimAtPath("/root/Deformables").GetChildren()):
        if p.GetTypeName() == "Mesh" and str(p.GetPath()) != BAG:
            p.SetActive(False)
    rob = stage.GetPrimAtPath("/root/Robots")
    if rob:
        rob.SetActive(False)

bag = stage.GetPrimAtPath(BAG)
pts0 = [tuple(map(float, v)) for v in bag.GetAttribute("points").Get()]
cx = sum(p[0] for p in pts0) / len(pts0); cy = sum(p[1] for p in pts0) / len(pts0)
ztop = max(p[2] for p in pts0)
wal = stage.GetPrimAtPath(W)
col = stage.GetPrimAtPath(W + "/wallet_01_aabb")
HZ = 0.01155
if "rest" not in variants:
    wal.GetAttribute("xformOp:translate").Set(Gf.Vec3d(cx, cy, ztop + 0.03 + HZ))
    wal.GetAttribute("xformOp:orient").Set(Gf.Quatf(1, 0, 0, 0))
if "noguide" in variants:
    col.GetAttribute("purpose").Set("default")
if "co2mm" in variants:
    pc = PhysxSchema.PhysxCollisionAPI.Apply(col)
    pc.CreateContactOffsetAttr(0.002); pc.CreateRestOffsetAttr(0.0)
if "iters16" in variants:
    prb = PhysxSchema.PhysxRigidBodyAPI.Apply(wal)
    prb.CreateSolverPositionIterationCountAttr(16); prb.CreateSolverVelocityIterationCountAttr(4)
if "nodepen" in variants:
    wal.RemoveProperty("physxRigidBody:maxDepenetrationVelocity")
for v in variants:
    if v.startswith("bagco"):
        bag.GetAttribute("physxCollision:contactOffset").Set(float(v[5:]) / 1000)
    if v.startswith("bagrest"):
        bag.GetAttribute("physxCollision:restOffset").Set(float(v[7:]) / 1000)
    if v.startswith("thick"):
        stage.GetPrimAtPath(BAG + "_physics_material").GetAttribute("omniphysics:surfaceThickness").Set(float(v[5:]) / 1000)
    if v.startswith("dep"):  # wallet maxDepenetrationVelocity = value [m/s]
        wal.GetAttribute("physxRigidBody:maxDepenetrationVelocity").Set(float(v[3:]))
    if v.startswith("mass"):
        wal.GetAttribute("physics:mass").Set(float(v[4:]))
PAD = "/root/PadTest"
if "pad" in variants:  # exactly like isaac_doab/level2/gripper.py box(): dynamic body, Cube collider, contactOffset 2 mm
    xf = UsdGeom.Xform.Define(stage, PAD)
    xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(cx, cy, ztop + 0.03 + 0.006))
    # the pad takes the sleeve centre; the wallet goes 1 m away (off the sleeve, still on the table? no: just far)
    wal.GetAttribute("xformOp:translate").Set(Gf.Vec3d(cx, cy + 5.0, 2.0))
    rb = UsdPhysics.RigidBodyAPI.Apply(xf.GetPrim())
    UsdPhysics.MassAPI.Apply(xf.GetPrim()).CreateMassAttr(0.08)
    prb = PhysxSchema.PhysxRigidBodyAPI.Apply(xf.GetPrim())
    prb.CreateSolverPositionIterationCountAttr(16); prb.CreateSolverVelocityIterationCountAttr(4)
    c = UsdGeom.Cube.Define(stage, PAD + "/pad"); c.CreateSizeAttr(2.0)
    c.AddScaleOp().Set(Gf.Vec3f(0.028, 0.011, 0.006))
    UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    PhysxSchema.PhysxCollisionAPI.Apply(c.GetPrim()).CreateContactOffsetAttr(0.002)
    if "padcap" in variants:  # the exporter's depenetration cap on the pad too
        prb.CreateMaxDepenetrationVelocityAttr(0.05)

physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
dt, t = 1 / 960.0, 0.0
def zpos(path):
    tf = physx.get_rigidbody_transformation(path)
    return [float(v) for v in tf["position"]] if tf and tf.get("ret_val") else None
trace = []
n = int(seconds * 960)
for i in range(n + 1):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i % 96 == 0 or i == n:
        w = zpos(W); pts = bag.GetAttribute("points").Get()
        under = [p[2] for p in pts if abs(p[0] - w[0]) < 0.04 and abs(p[1] - w[1]) < 0.09] if w else []
        row = {"t": round(t, 3), "wallet_bottom_z": round(w[2] - HZ + 0.00155, 5) if w else None,
               "sleeve_z_under_wallet_max": round(max(under), 5) if under else None,
               "sleeve_z_max": round(max(p[2] for p in pts), 5), "sleeve_z_min": round(min(p[2] for p in pts), 5)}
        if "pad" in variants:
            pz = zpos(PAD); row["pad_bottom_z"] = round(pz[2] - 0.006, 5) if pz else None
            pu = [p[2] for p in pts if abs(p[0] - pz[0]) < 0.02 and abs(p[1] - pz[1]) < 0.02]
            row["sleeve_z_under_pad_max"] = round(max(pu), 5) if pu else None
        trace.append(row)
end = trace[-1]
pen = (end["sleeve_z_under_wallet_max"] or 0) - end["wallet_bottom_z"] if end["wallet_bottom_z"] else None
w0 = list(map(float, stage.GetPrimAtPath(W).GetAttribute("xformOp:translate").Get()))
res = {"variants": sorted(variants), "sleeve_initial_top_z": round(ztop, 5),
       "penetration_m(sleeve_above_wallet_bottom)": round(pen, 5) if pen is not None else None,
       "drift_sleeve_max_disp": round(max(math.dist(a, tuple(map(float, b))) for a, b in zip(pts0, bag.GetAttribute("points").Get())), 5),
       "trace": trace}
print("RESULT " + json.dumps(res))
app.close()
