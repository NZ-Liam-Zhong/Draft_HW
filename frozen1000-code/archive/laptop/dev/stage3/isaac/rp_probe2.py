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
GRAVITY = True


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


class Run:
    def __init__(self, physx, sim, ratio, gravity=True, drive_damping=None):
        from pxr import Gf, PhysxSchema, Usd, UsdPhysics, UsdUtils

        self.physx, self.sim = physx, sim
        self.stage = Usd.Stage.CreateInMemory()
        self.z0 = build(self.stage, ratio)
        st = self.stage
        if not gravity:
            for p in ("/World/screw",):
                PhysxSchema.PhysxRigidBodyAPI.Apply(st.GetPrimAtPath(p)).CreateDisableGravityAttr(True)
        if drive_damping is not None:
            d = UsdPhysics.DriveAPI.Apply(st.GetPrimAtPath("/World/turn"), "angular")
            d.CreateTypeAttr("force")
            d.CreateStiffnessAttr(0.0)
            d.CreateDampingAttr(float(drive_damping))
            d.CreateTargetVelocityAttr(0.0)
        self.set_torque(0.0)
        self.sid = UsdUtils.StageCache.Get().Insert(st).ToLongInt()
        sim.attach_stage(self.sid)
        self.t, self.dt = 0.0, 1.0 / 500
        self.turn, self.prev = 0.0, None
        self.step(1)

    def set_torque(self, tz, fx=0.0):
        from pxr import Gf
        p = self.stage.GetPrimAtPath("/World/screw")
        p.GetAttribute("physxForce:torque").Set(Gf.Vec3f(0, 0, tz))
        p.GetAttribute("physxForce:force").Set(Gf.Vec3f(fx, 0, 0))

    def enable(self, paths, on):
        for p in paths:
            self.stage.GetPrimAtPath(p).GetAttribute("physics:jointEnabled").Set(bool(on))

    def read(self, path="/World/screw"):
        s = self.physx.get_rigidbody_transformation(path)
        return list(s["position"]), list(s["rotation"])

    def step(self, n):
        for _ in range(n):
            self.sim.simulate(self.dt, self.t)
            self.sim.fetch_results()
            self.t += self.dt
            p, q = self.read()
            a = yaw(q)
            if self.prev is not None:
                self.turn += (a - self.prev + math.pi) % (2 * math.pi) - math.pi
            self.prev = a
        return self.snap()

    def snap(self):
        p, q = self.read()
        c, _ = self.read("/World/carrier")
        return {"t": round(self.t, 3), "z": round(p[2] - self.z0, 6), "turns": round(self.turn / (2 * math.pi), 4),
                "xy": [round(p[0], 5), round(p[1], 5)], "carrier_dz": round(c[2] - p[2], 6)}

    def close(self):
        from pxr import UsdUtils
        self.sim.detach_stage()
        UsdUtils.StageCache.Get().Erase(self.stage)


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
    res = {}
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface

        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        R = -360.0 / PITCH
        # A: no gear, no gravity: does +z torque give +yaw?
        r = Run(physx, sim, R, gravity=False)
        r.enable(["/World/gear", "/World/slide"], False)
        r.set_torque(1e-5)
        res["A_free_spin_plus_torque"] = r.step(100)
        r.close()
        # B: gear on, no gravity, no torque: spontaneous motion?
        r = Run(physx, sim, R, gravity=False)
        res["B_rest_no_gravity"] = r.step(250)
        r.close()
        # C: gear on, gravity, torque +z 0.5 s then 0 for 0.5 s, then -z 0.5 s
        r = Run(physx, sim, R, gravity=True)
        seq = [r.snap()]
        r.set_torque(TORQUE); seq.append(r.step(250))
        r.set_torque(0.0); seq.append(r.step(250))
        r.set_torque(-TORQUE); seq.append(r.step(250))
        res["C_torque_seq"] = seq
        r.close()
        # D: same with an angular damping drive on the turn (thread friction), small torque
        for damp in (1e-4, 1e-3):
            r = Run(physx, sim, R, gravity=True, drive_damping=damp)
            seq = [r.snap()]
            r.set_torque(TORQUE); seq.append(r.step(250))
            r.set_torque(0.0); seq.append(r.step(250))
            res[f"D_damping_{damp}"] = seq
            r.close()
        # E: toggle slide+gear: turn some, disable, push sideways + let fall, realign by hand? just re-enable
        r = Run(physx, sim, R, gravity=True, drive_damping=1e-4)
        seq = [r.snap()]
        r.set_torque(TORQUE); seq.append(r.step(250))
        r.set_torque(0.0)
        r.enable(["/World/slide", "/World/gear"], False); seq.append(r.step(25))
        seq.append({"note": "re-enable"})
        r.enable(["/World/slide", "/World/gear"], True); seq.append(r.step(1)); seq.append(r.step(50))
        r.set_torque(TORQUE); seq.append(r.step(250))
        res["E_toggle"] = seq
        r.close()
    except Exception:  # noqa: BLE001
        import traceback
        res["error"] = traceback.format_exc()
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1), flush=True)
    print("DONE", flush=True)
    app.close()


if __name__ == "__main__":
    sys.exit(main())
