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


def build(stage, ratio, axis_mode, damping, gravity=True, gear=True, topo="T1", carrier_mass=0.001, drive_on="turn", body_damp=None, solver="TGS", iters=None):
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
    ps.CreateSolverTypeAttr(solver)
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
    m.CreateMassAttr(carrier_mass)
    m.CreateDiagonalInertiaAttr(Gf.Vec3f(*([carrier_mass * 1e-5] * 3)))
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

    if topo == "T1":  # block -slide-> carrier -turn-> screw
        sb0, sb1, sp0 = "/World/block", "/World/carrier", (0, 0, Z_SCREW - 0.02)
        tb0, tb1, tp0 = "/World/carrier", "/World/screw", (0, 0, 0)
    else:  # T2: block -turn-> carrier (hub) -slide-> screw
        tb0, tb1, tp0 = "/World/block", "/World/carrier", (0, 0, Z_SCREW - 0.02)
        sb0, sb1, sp0 = "/World/carrier", "/World/screw", (0, 0, 0)
    pr = UsdPhysics.PrismaticJoint.Define(stage, "/World/slide")
    pr.CreateAxisAttr(axis)
    pr.CreateBody0Rel().SetTargets([Sdf.Path(sb0)])
    pr.CreateBody1Rel().SetTargets([Sdf.Path(sb1)])
    frames(pr, sp0)
    rv = UsdPhysics.RevoluteJoint.Define(stage, "/World/turn")
    rv.CreateAxisAttr(axis)
    rv.CreateBody0Rel().SetTargets([Sdf.Path(tb0)])
    rv.CreateBody1Rel().SetTargets([Sdf.Path(tb1)])
    frames(rv, tp0)
    if body_damp is not None:
        PhysxSchema.PhysxRigidBodyAPI.Apply(sc.GetPrim()).CreateAngularDampingAttr(float(body_damp))
    if iters is not None:
        PhysxSchema.PhysxRigidBodyAPI.Apply(sc.GetPrim()).CreateSolverPositionIterationCountAttr(int(iters))
    if damping and drive_on == "turn":
        d = UsdPhysics.DriveAPI.Apply(rv.GetPrim(), "angular")
        d.CreateTypeAttr("force")
        d.CreateStiffnessAttr(0.0)
        d.CreateDampingAttr(float(damping))
        d.CreateTargetVelocityAttr(0.0)
    if damping and drive_on == "slide":
        d = UsdPhysics.DriveAPI.Apply(pr.GetPrim(), "linear")
        d.CreateTypeAttr("force")
        d.CreateStiffnessAttr(0.0)
        d.CreateDampingAttr(float(damping))
        d.CreateTargetVelocityAttr(0.0)
    rp = PhysxSchema.PhysxPhysicsRackAndPinionJoint.Define(stage, "/World/gear")
    rp.CreateBody0Rel().SetTargets([Sdf.Path(tb1)])  # pinion: the hinge's moving body
    rp.CreateBody1Rel().SetTargets([Sdf.Path(sb1)])  # rack: the slide's moving body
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

    def enable(self, paths, on):
        for p in paths:
            self.stage.GetPrimAtPath(p).GetAttribute("physics:jointEnabled").Set(bool(on))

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
        from pxr import Gf, PhysicsSchemaTools

        def world(path):
            got = physx.get_rigidbody_transformation(path)
            p, q = got["position"], got["rotation"]
            return Gf.Matrix4d().SetRotateOnly(Gf.Quatd(q[3], q[0], q[1], q[2])) * Gf.Matrix4d().SetTranslate(Gf.Vec3d(*p))

        def set0(stage, joint, m):
            t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
            j = stage.GetPrimAtPath(joint)
            j.GetAttribute("physics:localPos0").Set(Gf.Vec3f(*t))
            j.GetAttribute("physics:localRot0").Set(Gf.Quatf(q.GetReal(), Gf.Vec3f(*q.GetImaginary())))

        def reanchor(stage):
            # slide: frame0 (in block) = W_block^-1 * W_carrier (frame1 identity): x = 0 where the carrier is now
            set0(stage, "/World/slide", world("/World/carrier") * world("/World/block").GetInverse())
            # turn: frame0 (in carrier) = W_carrier^-1 * W_screw
            set0(stage, "/World/turn", world("/World/screw") * world("/World/carrier").GetInverse())

        variants = [
            ("A_disable_turn_gear", 0.02, ["/World/turn", "/World/gear"], False),
            ("B_disable_and_zero_damping", 0.02, ["/World/turn", "/World/gear"], True),
            ("F_turn_always_cm0.02_toggle_slide_gear", 0.02, ["/World/slide", "/World/gear"], False),
            ("F_turn_always_cm0.002_toggle_slide_gear", 0.002, ["/World/slide", "/World/gear"], False),
        ]
        for key, cm, toggle, zero_damp in variants:
            try:
                r = Run(physx, sim, ratio=-360 / PITCH, axis_mode="z", topo="T1", carrier_mass=cm, damping=1e-5, drive_on="turn")
                seq = [("rest", r.step(250))]
                r.torque = 0.004
                b = r.snap()
                a = r.step(250)
                a["mm_per_turn"] = round(1e3 * (a["dz"] - b["dz"]) / (a["turns"] - b["turns"]), 4) if a["turns"] != b["turns"] else None
                seq.append(("torque+", a))
                r.torque = 0.0
                seq.append(("hold", r.step(250)))
                if zero_damp:
                    r.stage.GetPrimAtPath("/World/turn").GetAttribute("drive:angular:physics:damping").Set(0.0)
                r.enable(toggle, False)
                seq.append(("off_falls", r.step(150)))
                if zero_damp:
                    r.stage.GetPrimAtPath("/World/turn").GetAttribute("drive:angular:physics:damping").Set(1e-5)
                reanchor(r.stage)
                r.enable(toggle, True)
                seq.append(("re_enabled", r.step(1)))
                r.torque = 0.004
                b = r.snap()
                a = r.step(250)
                a["mm_per_turn"] = round(1e3 * (a["dz"] - b["dz"]) / (a["turns"] - b["turns"]), 4) if a["turns"] != b["turns"] else None
                seq.append(("torque+_after", a))
                res[key] = seq
                r.close()
            except Exception:  # noqa: BLE001
                import traceback
                res[key] = traceback.format_exc()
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
