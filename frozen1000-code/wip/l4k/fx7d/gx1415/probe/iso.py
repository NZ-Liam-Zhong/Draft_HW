"""Isolation (fixer 7d): only static scenery + rear caster assembly ('caster'), or a lone tyre cylinder body on the bench ('wheel').
usage: iso.py scene.usda caster|wheel|caster_effort out.json"""
import json, sys
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdUtils, Sdf, UsdGeom, UsdPhysics, Gf
from omni.physx import get_physx_simulation_interface, get_physx_interface
usda, var, out = sys.argv[1:4]
if "approx" in var:
    import carb; carb.settings.get_settings().set("/physics/collisionApproximateCylinders", True)
stage = Usd.Stage.Open(usda)
for p in list(stage.GetPrimAtPath("/root").GetChildren()):
    if p.GetName() in ("Objects", "Mechanisms"):
        p.SetActive(False)
import carb; print("approxcyl", carb.settings.get_settings().get("/physics/collisionApproximateCylinders"))
for p in stage.GetPrimAtPath("/root/Robots").GetChildren():
    if p.GetName() != "rear_caster_assembly" or var.startswith("wheel"):
        p.SetActive(False)
if var.endswith("effort"):
    for p in stage.Traverse():
        if p.GetTypeName() == "PhysicsRevoluteJoint" and "axle" in p.GetName():
            p.AddAppliedSchema("PhysxJointAxisAPI:angular")
            for k in ("static", "dynamic"):
                p.CreateAttribute(f"physxJointAxis:angular:{k}FrictionEffort", Sdf.ValueTypeNames.Float).Set(0.001)
            p.GetAttribute("physxJoint:jointFriction").Set(0.0)
track = "/root/Robots/rear_caster_assembly/rear_caster"
A = stage.GetPrimAtPath("/root/Robots/rear_caster_assembly")
if var == "noartic":
    A.RemoveAppliedSchema("PhysicsArticulationRootAPI"); A.RemoveAppliedSchema("PhysxArticulationAPI")
if var == "nodrive":
    for p in stage.Traverse():
        if p.GetTypeName() == "PhysicsRevoluteJoint" and "axle" in p.GetName():
            p.RemoveAppliedSchema("PhysicsDriveAPI:angular")
if var == "nograv":
    stage.GetPrimAtPath("/root/PhysicsScene").GetAttribute("physics:gravityMagnitude").Set(0.0)
if var == "lift":  # 1 mm above bench, then gravity drops it
    for p in A.GetChildren():
        a = p.GetAttribute("xformOp:translate")
        if a: v = a.Get(); a.Set(Gf.Vec3d(v[0], v[1], v[2] + 0.001))
if var.startswith("caster_co"):
    co = float(var[9:])
    for p in Usd.PrimRange(A):
        if p.GetName().startswith("rear_caster_tire"):
            p.AddAppliedSchema("PhysxCollisionAPI")
            p.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(co)
            p.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(0.0)
if var.startswith("facet"):
    import math, re
    N = int(re.match(r"facet(\d+)", var).group(1))
    for p in list(Usd.PrimRange(A)):
        if p.GetName().startswith("rear_caster_tire"):
            par = p.GetParent(); nm = p.GetName() + "_hull"
            mat = p.GetRelationship("material:binding:physics").GetTargets()
            p.SetActive(False)
            m = UsdGeom.Mesh.Define(stage, par.GetPath().AppendChild(nm))
            r, h = 0.052, 0.047
            pts = [Gf.Vec3f(r * math.cos(2 * math.pi * (k + 0.5) / N), r * math.sin(2 * math.pi * (k + 0.5) / N), z) for z in (-h / 2, h / 2) for k in range(N)]
            m.CreatePointsAttr(pts)
            fc, fi = [], []
            for k in range(N):
                fc.append(4); fi += [k, (k + 1) % N, N + (k + 1) % N, N + k]
            fc += [N, N]; fi += list(range(N))[::-1] + list(range(N, 2 * N))
            m.CreateFaceVertexCountsAttr(fc); m.CreateFaceVertexIndicesAttr(fi)
            mp = m.GetPrim(); UsdPhysics.CollisionAPI.Apply(mp); UsdPhysics.MeshCollisionAPI.Apply(mp).CreateApproximationAttr("convexHull")
            mp.AddAppliedSchema("PhysxConvexHullCollisionAPI")
            mp.CreateAttribute("physxConvexHullCollision:hullVertexLimit", Sdf.ValueTypeNames.Int).Set(min(255, 2 * N))
            if mat: mp.CreateRelationship("material:binding:physics").SetTargets(mat)
    if "eff" in var:
        for p in stage.Traverse():
            if p.GetTypeName() == "PhysicsRevoluteJoint" and "axle" in p.GetName():
                p.AddAppliedSchema("PhysxJointAxisAPI:angular")
                for k in ("static", "dynamic"):
                    p.CreateAttribute(f"physxJointAxis:angular:{k}FrictionEffort", Sdf.ValueTypeNames.Float).Set(0.001)
                p.GetAttribute("physxJoint:jointFriction").Set(0.0)
if "slope" in var:
    import math, re
    d = math.radians(float(re.search(r"slope([\d.]+)", var).group(1)))
    stage.GetPrimAtPath("/root/PhysicsScene").GetAttribute("physics:gravityDirection").Set(Gf.Vec3f(math.sin(d), 0, -math.cos(d)))
if var.startswith("iter"):
    n = int(var[4:].split("_")[0])
    A.CreateAttribute("physxArticulation:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(n)
    A.CreateAttribute("physxArticulation:solverVelocityIterationCount", Sdf.ValueTypeNames.Int).Set(4)
if var == "nogyro":
    for p in stage.Traverse():
        if p.GetName().startswith("rear_caster_wheel"):
            p.GetAttribute("physics:diagonalInertia").Set(Gf.Vec3f(0.0004, 0.0004, 0.0004))
if var.startswith("wheel"):
    import math
    x = UsdGeom.Xform.Define(stage, "/root/W"); x.AddTranslateOp().Set(Gf.Vec3d(0.4, 0.3, 0.802))
    a = 0.043 if "rot" in var else 0.0
    q = Gf.Rotation(Gf.Vec3d(0, 1, 0), math.degrees(a)) * Gf.Rotation(Gf.Vec3d(1, 0, 0), 90)
    qq = q.GetQuat(); x.AddOrientOp().Set(Gf.Quatf(qq.GetReal(), *[float(v) for v in qq.GetImaginary()]))
    UsdPhysics.RigidBodyAPI.Apply(x.GetPrim()); m = UsdPhysics.MassAPI.Apply(x.GetPrim()); m.CreateMassAttr(0.5 if "heavy" in var else 0.18)
    c = UsdGeom.Cylinder.Define(stage, "/root/W/tire"); c.CreateAxisAttr("Z"); c.CreateRadiusAttr(0.052); c.CreateHeightAttr(0.047)
    UsdPhysics.CollisionAPI.Apply(c.GetPrim())
    if "nosleep" in var:
        x.GetPrim().AddAppliedSchema("PhysxRigidBodyAPI"); x.GetPrim().CreateAttribute("physxRigidBody:sleepThreshold", Sdf.ValueTypeNames.Float).Set(0.0)
    track = "/root/W"
sim, px = get_physx_simulation_interface(), get_physx_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
hz, t, rows = 500, 0.0, []
for i in range(int(3.0 * hz) + 1):
    if i:
        sim.simulate(1 / hz, t); sim.fetch_results(); t += 1 / hz
    if i % 150 == 0:
        g = px.get_rigidbody_transformation(track)
        rows.append([round(t, 2)] + [round(1000 * v, 2) for v in g["position"]])
json.dump(rows, open(out, "w"))
print(var, rows)
app.close()
