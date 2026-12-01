"""Probe 3: rack-and-pinion with the gear's local frames aligned to the hinge/slide axes; torque as a force couple.

    OMNI_KIT_ACCEPT_EULA=YES <isaac python> rp_probe3.py <out.json> [--gpu 0]
"""

import argparse
import json
import math
import os
import sys

PITCH = 0.002
R_SCREW = 0.006
Z_SCREW = 0.04 + 0.015 + 0.002


def q_x_to_z():
    # rotation about +y by -90 deg maps +x to +z: (w, x, y, z)
    a = -math.pi / 4
    return (math.cos(a), 0.0, math.sin(a), 0.0)


def build(stage, ratio, axis_mode, damping, gravity=True, gear=True):
    from pxr import Gf, PhysxSchema, Sdf, UsdGeom, UsdPhysics

    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())
    scene = UsdPhysics.Scene.Define(stage, "/World/physicsScene")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81 if gravity else 0.0)
    ps = PhysxSchema.PhysxSceneAPI.Apply(scene.GetPrim())
    ps.CreateEnableGPUDynamicsAttr(False)
    ps.CreateBroadphaseTypeAttr("MBP")
    ps.CreateSolverTypeAttr("TGS")
    g = UsdGeom.Cube.Define(stage, "/World/ground")
    g.CreateSizeAttr(1.0)
    g.AddTranslateOp().Set(Gf.Vec3d(0, 0, -0.5))
    UsdPhysics.CollisionAPI.Apply(g.GetPrim())
    blk = UsdGeom.Cube.Define(stage, "/World/block")
    blk.CreateSizeAttr(0.04)
    blk.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.02))
    UsdPhysics.CollisionAPI.Apply(blk.GetPrim())
    UsdPhysics.RigidBodyAPI.Apply(blk.GetPrim())
    UsdPhysics.MassAPI.Apply(blk.GetPrim()).CreateMassAttr(1.0)
    sc = UsdGeom.Cylinder.Define(stage, "/World/screw")
    sc.CreateRadiusAttr(R_SCREW)
    sc.CreateHeightAttr(0.03)
    sc.CreateAxisAttr("Z")
    sc.AddTranslateOp().Set(Gf.Vec3d(0, 0, Z_SCREW))
    UsdPhysics.CollisionAPI.Apply(sc.GetPrim())
    UsdPhysics.RigidBodyAPI.Apply(sc.GetPrim())
    UsdPhysics.MassAPI.Apply(sc.GetPrim()).CreateMassAttr(0.02)
    car = UsdGeom.Xform.Define(stage, "/World/carrier")
    car.AddTranslateOp().Set(Gf.Vec3d(0, 0, Z_SCREW))
    UsdPhysics.RigidBodyAPI.Apply(car.GetPrim())
    m = UsdPhysics.MassAPI.Apply(car.GetPrim())
    m.CreateMassAttr(0.001)
    m.CreateDiagonalInertiaAttr(Gf.Vec3f(1e-8, 1e-8, 1e-8))
    PhysxSchema.PhysxRigidBodyAPI.Apply(car.GetPrim()).CreateDisableGravityAttr(True)

    if axis_mode == "x_rotated":
        axis, w, x, y, z = "X", *q_x_to_z()
        rot = Gf.Quatf(w, Gf.Vec3f(x, y, z))
    else:
        axis, rot = "Z", Gf.Quatf(1, 0, 0, 0)

    def frames(j, p0):
        j.CreateLocalPos0Attr(Gf.Vec3f(*p0))
        j.CreateLocalRot0Attr(rot)
        j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
        j.CreateLocalRot1Attr(rot)
        j.CreateExcludeFromArticulationAttr(True)

    pr = UsdPhysics.PrismaticJoint.Define(stage, "/World/slide")
    pr.CreateAxisAttr(axis)
    pr.CreateBody0Rel().SetTargets([Sdf.Path("/World/block")])
    pr.CreateBody1Rel().SetTargets([Sdf.Path("/World/carrier")])
    frames(pr, (0, 0, Z_SCREW - 0.02))
    rv = UsdPhysics.RevoluteJoint.Define(stage, "/World/turn")
    rv.CreateAxisAttr(axis)
    rv.CreateBody0Rel().SetTargets([Sdf.Path("/World/carrier")])
    rv.CreateBody1Rel().SetTargets([Sdf.Path("/World/screw")])
    frames(rv, (0, 0, 0))
    if damping:
        d = UsdPhysics.DriveAPI.Apply(rv.GetPrim(), "angular")
        d.CreateTypeAttr("force")
        d.CreateStiffnessAttr(0.0)
        d.CreateDampingAttr(float(damping))
        d.CreateTargetVelocityAttr(0.0)
    rp = PhysxSchema.PhysxPhysicsRackAndPinionJoint.Define(stage, "/World/gear")
    rp.CreateBody0Rel().SetTargets([Sdf.Path("/World/screw")])
    rp.CreateBody1Rel().SetTargets([Sdf.Path("/World/carrier")])
    rp.CreateHingeRel().SetTargets([Sdf.Path("/World/turn")])
    rp.CreatePrismaticRel().SetTargets([Sdf.Path("/World/slide")])
    rp.CreateRatioAttr(float(ratio))
    frames(rp, (0, 0, 0))
    rp.CreateJointEnabledAttr(bool(gear))


def yaw(q):
    x, y, z, w = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


class Run:
    def __init__(self, physx, sim, **kw):
        from pxr import PhysicsSchemaTools, Usd, UsdUtils

        self.physx, self.sim = physx, sim
        self.stage = Usd.Stage.CreateInMemory()
        build(self.stage, **kw)
        self.sid = UsdUtils.StageCache.Get().Insert(self.stage).ToLongInt()
        sim.attach_stage(self.sid)
        self.body = PhysicsSchemaTools.sdfPathToInt("/World/screw")
        self.t, self.dt, self.turn, self.prev, self.torque = 0.0, 1.0 / 500, 0.0, None, 0.0
        self.step(1)
        self.z_start = self.read()[0][2]

    def read(self, path="/World/screw"):
        s = self.physx.get_rigidbody_transformation(path)
        return list(s["position"]), list(s["rotation"])

    def couple(self):
        if not self.torque:
            return
        p, _ = self.read()
        f = self.torque / (2 * R_SCREW)  # two tangential forces at +-r in x: torque about +z
        self.sim.apply_force_at_pos(self.sid, self.body, (0.0, f, 0.0), (p[0] + R_SCREW, p[1], p[2]))
        self.sim.apply_force_at_pos(self.sid, self.body, (0.0, -f, 0.0), (p[0] - R_SCREW, p[1], p[2]))

    def step(self, n):
        for _ in range(n):
            self.couple()
            self.sim.simulate(self.dt, self.t)
            self.sim.fetch_results()
            self.t += self.dt
            a = yaw(self.read()[1])
            if self.prev is not None:
                self.turn += (a - self.prev + math.pi) % (2 * math.pi) - math.pi
            self.prev = a
        return self.snap()

    def snap(self):
        p, _ = self.read()
        return {"t": round(self.t, 3), "dz": round(p[2] - getattr(self, "z_start", p[2]), 6),
                "turns": round(self.turn / (2 * math.pi), 4), "xy": [round(p[0], 6), round(p[1], 6)]}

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
        # 0: torque couple on a free-spinning screw (no gear, no gravity): expect turns = 0.5 a t^2 / 2pi
        r = Run(physx, sim, ratio=360 / PITCH, axis_mode="z", damping=0, gravity=False, gear=False)
        r.torque = 1e-5
        s = r.step(100)
        inertia = 0.5 * 0.02 * R_SCREW ** 2
        s["expected_turns"] = 0.5 * (1e-5 / inertia) * 0.2 ** 2 / (2 * math.pi)
        res["free_spin"] = s
        r.close()
        for axis_mode in ("z", "x_rotated"):
            for ratio in (360 / PITCH, -360 / PITCH):
                for damping in (0.0, 1e-5):
                    key = f"{axis_mode}_ratio{ratio:+.0f}_damp{damping}"
                    try:
                        r = Run(physx, sim, ratio=ratio, axis_mode=axis_mode, damping=damping)
                        seq = [r.step(250)]  # rest 0.5 s under gravity
                        r.torque = 0.002
                        seq.append(r.step(250))
                        r.torque = 0.0
                        seq.append(r.step(250))
                        r.torque = -0.002
                        seq.append(r.step(250))
                        res[key] = seq
                        r.close()
                    except Exception as exc:  # noqa: BLE001
                        res[key] = f"{type(exc).__name__}: {exc}"
                    print(key, json.dumps(res[key]), flush=True)
    except Exception:  # noqa: BLE001
        import traceback
        res["error"] = traceback.format_exc()
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print("DONE", flush=True)
    app.close()


if __name__ == "__main__":
    sys.exit(main())
