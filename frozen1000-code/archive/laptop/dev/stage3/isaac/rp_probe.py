"""Probe PhysX's rack-and-pinion joint in Isaac Sim 6.2: units of physics:ratio, sign, enable/disable behaviour.

    OMNI_KIT_ACCEPT_EULA=YES <isaac python> rp_probe.py <out.json> [--gpu 0]

A block resting on the ground; a screw (cylinder, axis +z) above it on a carrier body: block -prismatic(z)->
carrier -revolute(z)-> screw, and a rack-and-pinion between them. A constant torque about +z turns the screw;
we read how far it travelled per turn for a few ratio values, then disable/enable the revolute + gear and look for
a jump.
"""

import argparse
import json
import math
import os
import sys

PITCH = 0.002
TORQUE = 0.002


def build(stage, ratio, hinge_body0_carrier=True, gear_bodies="screw_carrier"):
    from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdPhysics

    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    world = UsdGeom.Xform.Define(stage, "/World")
    stage.SetDefaultPrim(world.GetPrim())
    scene = UsdPhysics.Scene.Define(stage, "/World/physicsScene")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81)
    ps = PhysxSchema.PhysxSceneAPI.Apply(scene.GetPrim())
    ps.CreateEnableGPUDynamicsAttr(False)
    ps.CreateBroadphaseTypeAttr("MBP")
    ps.CreateSolverTypeAttr("TGS")

    g = UsdGeom.Cube.Define(stage, "/World/ground")
    g.CreateSizeAttr(1.0)
    g.AddTranslateOp().Set(Gf.Vec3d(0, 0, -0.5))
    UsdPhysics.CollisionAPI.Apply(g.GetPrim())

    blk = UsdGeom.Cube.Define(stage, "/World/block")
    blk.CreateSizeAttr(1.0)
    blk.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.02))
    blk.AddScaleOp().Set(Gf.Vec3f(0.08, 0.08, 0.04))
    UsdPhysics.CollisionAPI.Apply(blk.GetPrim())
    UsdPhysics.RigidBodyAPI.Apply(blk.GetPrim())
    UsdPhysics.MassAPI.Apply(blk.GetPrim()).CreateMassAttr(1.0)

    sc = UsdGeom.Cylinder.Define(stage, "/World/screw")
    sc.CreateRadiusAttr(0.006)
    sc.CreateHeightAttr(0.03)
    sc.CreateAxisAttr("Z")
    sc.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.04 + 0.015 + 0.002))
    UsdPhysics.CollisionAPI.Apply(sc.GetPrim())
    UsdPhysics.RigidBodyAPI.Apply(sc.GetPrim())
    UsdPhysics.MassAPI.Apply(sc.GetPrim()).CreateMassAttr(0.02)

    car = UsdGeom.Xform.Define(stage, "/World/carrier")
    car.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.04 + 0.015 + 0.002))
    UsdPhysics.RigidBodyAPI.Apply(car.GetPrim())
    m = UsdPhysics.MassAPI.Apply(car.GetPrim())
    m.CreateMassAttr(0.002)
    m.CreateDiagonalInertiaAttr(Gf.Vec3f(1e-7, 1e-7, 1e-7))
    PhysxSchema.PhysxRigidBodyAPI.Apply(car.GetPrim()).CreateDisableGravityAttr(True)

    z_screw = 0.04 + 0.015 + 0.002
    pr = UsdPhysics.PrismaticJoint.Define(stage, "/World/slide")
    pr.CreateAxisAttr("Z")
    pr.CreateBody0Rel().SetTargets([Sdf.Path("/World/block")])
    pr.CreateBody1Rel().SetTargets([Sdf.Path("/World/carrier")])
    # block is scaled (0.08,0.08,0.04): localPos0 is in the block's scaled frame
    pr.CreateLocalPos0Attr(Gf.Vec3f(0, 0, (z_screw - 0.02) / 0.04))
    pr.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    pr.CreateExcludeFromArticulationAttr(True)

    rv = UsdPhysics.RevoluteJoint.Define(stage, "/World/turn")
    rv.CreateAxisAttr("Z")
    rv.CreateBody0Rel().SetTargets([Sdf.Path("/World/carrier")])
    rv.CreateBody1Rel().SetTargets([Sdf.Path("/World/screw")])
    rv.CreateExcludeFromArticulationAttr(True)

    rp = PhysxSchema.PhysxPhysicsRackAndPinionJoint.Define(stage, "/World/gear")
    b0, b1 = ("/World/screw", "/World/carrier") if gear_bodies == "screw_carrier" else ("/World/carrier", "/World/screw")
    rp.CreateBody0Rel().SetTargets([Sdf.Path(b0)])
    rp.CreateBody1Rel().SetTargets([Sdf.Path(b1)])
    rp.CreateHingeRel().SetTargets([Sdf.Path("/World/turn")])
    rp.CreatePrismaticRel().SetTargets([Sdf.Path("/World/slide")])
    rp.CreateRatioAttr(float(ratio))
    rp.CreateExcludeFromArticulationAttr(True)

    f = sc.GetPrim()
    f.AddAppliedSchema("PhysxForceAPI")
    f.CreateAttribute("physxForce:torque", Sdf.ValueTypeNames.Vector3f).Set(Gf.Vec3f(0, 0, TORQUE))
    f.CreateAttribute("physxForce:force", Sdf.ValueTypeNames.Vector3f).Set(Gf.Vec3f(0, 0, 0))
    f.CreateAttribute("physxForce:worldFrameEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    f.CreateAttribute("physxForce:forceEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    f.CreateAttribute("physxForce:mode", Sdf.ValueTypeNames.Token).Set("force")
    return z_screw


def yaw(q):
    x, y, z, w = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def run_case(physx, sim, ratio, seconds=1.0, toggle=False, gear_bodies="screw_carrier"):
    from pxr import Usd, UsdUtils

    stage = Usd.Stage.CreateInMemory()
    z0 = build(stage, ratio, gear_bodies=gear_bodies)
    sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
    sim.attach_stage(sid)
    dt, t = 1.0 / 500, 0.0
    unwrapped, prev = 0.0, None
    rows = []
    out = {"ratio": ratio, "gear_bodies": gear_bodies}

    def read():
        s = physx.get_rigidbody_transformation("/World/screw")
        return list(s["position"]), list(s["rotation"])

    p_start = None
    for i in range(int(seconds * 500)):
        sim.simulate(dt, t)
        sim.fetch_results()
        t += dt
        p, q = read()
        a = yaw(q)
        if prev is not None:
            d = a - prev
            d = (d + math.pi) % (2 * math.pi) - math.pi
            unwrapped += d
        prev = a
        if p_start is None:
            p_start = p
        if toggle and i == int(0.5 * seconds * 500):
            # disable turn + gear, step 50, re-enable: look for a jump
            for path in ("/World/turn", "/World/gear"):
                stage.GetPrimAtPath(path).GetAttribute("physics:jointEnabled").Set(False)
            before = p
            for _ in range(50):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
            mid, _ = read()
            for path in ("/World/turn", "/World/gear"):
                stage.GetPrimAtPath(path).GetAttribute("physics:jointEnabled").Set(True)
            sim.simulate(dt, t)
            sim.fetch_results()
            t += dt
            after, _ = read()
            out["toggle"] = {"z_before": before[2], "z_while_off": mid[2], "z_after_on": after[2]}
            prev = yaw(read()[1])
        if i % 50 == 0:
            rows.append([round(t, 3), round(p[2] - z0, 6), round(unwrapped, 4), [round(v, 5) for v in p[:2]]])
    p, q = read()
    turns = unwrapped / (2 * math.pi)
    dz = p[2] - p_start[2]
    out.update(turns=turns, dz=dz, dz_per_turn=(dz / turns if abs(turns) > 1e-6 else None),
               lateral=math.hypot(p[0], p[1]), rows=rows)
    sim.detach_stage()
    UsdUtils.StageCache.Get().Erase(stage)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--gpu", type=int, default=None)
    a = ap.parse_args()
    config = {"headless": True}
    if a.gpu is not None:
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
    from isaacsim import SimulationApp

    app = SimulationApp(config)
    res = {"pitch": PITCH, "torque": TORQUE, "cases": []}
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface

        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        for ratio, gb in ((360.0 / PITCH, "screw_carrier"), (2 * math.pi / PITCH, "screw_carrier"),
                          (360.0 / PITCH, "carrier_screw"), (-360.0 / PITCH, "screw_carrier")):
            try:
                res["cases"].append(run_case(physx, sim, ratio, gear_bodies=gb))
            except Exception as exc:  # noqa: BLE001
                res["cases"].append({"ratio": ratio, "error": f"{type(exc).__name__}: {exc}"})
            print(json.dumps(res["cases"][-1])[:400], flush=True)
        res["toggle"] = run_case(physx, sim, 360.0 / PITCH, toggle=True)
        print(json.dumps(res["toggle"])[:600], flush=True)
    except Exception as exc:  # noqa: BLE001
        import traceback

        res["error"] = traceback.format_exc()
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print("DONE", flush=True)
    app.close()


if __name__ == "__main__":
    sys.exit(main())
