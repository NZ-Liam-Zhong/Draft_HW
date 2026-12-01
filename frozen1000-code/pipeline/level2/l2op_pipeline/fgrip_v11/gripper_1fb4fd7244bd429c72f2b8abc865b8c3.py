"""Floating parallel-jaw gripper for the level-2 doability harness.

Geometry follows the Robotiq 2F-85: 85 mm stroke, 22 mm wide x 50 mm long pads, ~0.9 kg hand.
Built entirely under /World/Doab/Gripper<i> in a separate (anonymous) layer; the scene layer is untouched.

* palm  : a KINEMATIC rigid body, moved each physics step to the commanded pose (kinematic target).
* finger: two DYNAMIC rigid bodies on prismatic joints (local Y) to the palm, each with a position drive whose
          force is capped at ``max_force`` N (the squeeze force). No joints to scene objects, ever.

Gripper frame = TCP (centre between the pad faces, 15 mm above the fingertips).  With the identity
quaternion the fingers point DOWN (approach = world -Z) and open along world Y.  Quaternions are xyzw.
"""
from __future__ import annotations

import math

STROKE = float(__import__("os").environ.get("L2_STROKE", "0.085"))   # full opening (m); l2op fgrip overlay: per-scene jaw (L2_STROKE env), default 85 mm
PAD_HALF = (0.011, 0.006, 0.028)   # x (width), y (thickness), z (length) half extents
PAD_CENTER_Z = 0.013    # pad box centre above the TCP -> tips 15 mm below TCP
PALM_HALF = (0.035, 0.070, 0.025)
PALM_CENTER_Z = 0.070
FINGER_MASS = 0.08
CLOSE_OVERTRAVEL = 0.006
DRIVE_K = 4000.0          # N/m finger position drive
DRIVE_D = 40.0
CLOSE_SPEED = 0.15
import os as _os
TORSIONAL_R = float(_os.environ.get('DOAB_TORSIONAL_R', '0.01'))        # m/s per finger, like a 2F-85 at mid speed  # close target goes past centre so the drive saturates at max_force on an object


def build(stage, layer, path: str, pos, quat_xyzw, max_force: float = 80.0, pad_friction: float = 1.0):
    """Author one gripper at ``path`` into ``layer`` (made the edit target while authoring)."""
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, PhysxSchema

    old = stage.GetEditTarget()
    stage.SetEditTarget(Usd.EditTarget(layer))
    try:
        root = UsdGeom.Xform.Define(stage, path)
        mat_path = path + "/PadMaterial"
        mat = UsdShade.Material.Define(stage, mat_path)
        pm = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
        pm.CreateStaticFrictionAttr(pad_friction)
        pm.CreateDynamicFrictionAttr(pad_friction)
        pm.CreateRestitutionAttr(0.0)
        x, y, z = pos
        qx, qy, qz, qw = quat_xyzw

        def body(name, kinematic, mass):
            xf = UsdGeom.Xform.Define(stage, f"{path}/{name}")
            xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(x, y, z))
            xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(qw, qx, qy, qz))
            prim = xf.GetPrim()
            rb = UsdPhysics.RigidBodyAPI.Apply(prim)
            rb.CreateKinematicEnabledAttr(kinematic)
            UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(mass)
            prb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
            prb.CreateSolverPositionIterationCountAttr(16)
            prb.CreateSolverVelocityIterationCountAttr(4)
            if not kinematic:
                prb.CreateDisableGravityAttr(True)  # fingers' weight is carried by the hand (as on a real arm)
            return prim

        def box(parent, name, half, center, color):
            c = UsdGeom.Cube.Define(stage, f"{parent}/{name}")
            c.CreateSizeAttr(2.0)
            c.AddTranslateOp().Set(Gf.Vec3d(*center))
            c.AddScaleOp().Set(Gf.Vec3f(*half))
            c.CreateDisplayColorAttr([Gf.Vec3f(*color)])
            UsdPhysics.CollisionAPI.Apply(c.GetPrim())
            pc = PhysxSchema.PhysxCollisionAPI.Apply(c.GetPrim())
            pc.CreateContactOffsetAttr(0.002)
            if TORSIONAL_R > 0:  # pad patch friction against twisting about the closing axis (real pads are patches)
                pc.CreateTorsionalPatchRadiusAttr(TORSIONAL_R)
                pc.CreateMinTorsionalPatchRadiusAttr(TORSIONAL_R)
            UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(
                mat, UsdShade.Tokens.weakerThanDescendants, "physics")
            return c

        palm = body("palm", True, 0.9)
        PhysxSchema.PhysxContactReportAPI.Apply(palm).CreateThresholdAttr(0.0)  # palm contact forces (relaxed rule)
        box(palm.GetPath(), "housing", PALM_HALF, (0, 0, PALM_CENTER_Z), (0.12, 0.12, 0.13))
        for side, sgn in (("left", 1.0), ("right", -1.0)):
            f = body(f"finger_{side}", False, FINGER_MASS)
            cr = PhysxSchema.PhysxContactReportAPI.Apply(f)  # finger-force monitor reads these contacts' impulses
            cr.CreateThresholdAttr(0.0)
            # pad inner face sits at the joint position (finger origin = palm origin + s * Y)
            box(f.GetPath(), "pad", PAD_HALF, (0, sgn * PAD_HALF[1], PAD_CENTER_Z), (0.05, 0.05, 0.05))
            j = UsdPhysics.PrismaticJoint.Define(stage, f"{path}/joint_{side}")
            j.CreateBody0Rel().SetTargets([palm.GetPath()])
            j.CreateBody1Rel().SetTargets([f.GetPath()])
            j.CreateAxisAttr("Y")
            j.CreateLocalPos0Attr(Gf.Vec3f(0, 0, 0))
            j.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
            j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
            j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
            lo, hi = -CLOSE_OVERTRAVEL, STROKE / 2 + 0.002
            j.CreateLowerLimitAttr(lo if sgn > 0 else -hi)
            j.CreateUpperLimitAttr(hi if sgn > 0 else -lo)
            d = UsdPhysics.DriveAPI.Apply(j.GetPrim(), "linear")
            d.CreateTypeAttr("force")
            # Squeeze force is set by the harness each step (target = finger position - F/k, ramped closing), not by
            # a far-off target: a capped drive told to go 40 mm past contact punches through a box in PhysX
            # (2026-11-12 test: 80 N cap -> pads 26 mm into a 72 mm carton).
            d.CreateStiffnessAttr(DRIVE_K)
            d.CreateDampingAttr(DRIVE_D)
            d.CreateMaxForceAttr(1.5 * max_force)
            d.CreateTargetPositionAttr(sgn * STROKE / 2)
            # the finger body starts at its open position
            f.GetAttribute("xformOp:translate").Set(Gf.Vec3d(*_add(pos, _rot(quat_xyzw, (0, sgn * STROKE / 2, 0)))))
        return root
    finally:
        stage.SetEditTarget(old)


# ---- tiny quaternion helpers (xyzw) ----
def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _rot(q, v):
    p = _qmul(_qmul(q, (v[0], v[1], v[2], 0.0)), (-q[0], -q[1], -q[2], q[3]))
    return p[:3]


def _add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def qnorm(q):
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    return tuple(c / n for c in q)


def slerp(a, b, t):
    a, b = qnorm(a), qnorm(b)
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = tuple(-x for x in b), -d
    if d > 0.9995:
        return qnorm(tuple(x + t * (y - x) for x, y in zip(a, b)))
    th = math.acos(max(-1.0, min(1.0, d)))
    s = math.sin(th)
    wa, wb = math.sin((1 - t) * th) / s, math.sin(t * th) / s
    return tuple(wa * x + wb * y for x, y in zip(a, b))


def qangle(a, b):
    d = abs(sum(x * y for x, y in zip(qnorm(a), qnorm(b))))
    return 2 * math.acos(min(1.0, d))


def yaw_quat(deg):
    """Top-down gripper rotated about world Z by ``deg`` (fingers then open along the rotated Y)."""
    h = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(h), math.cos(h))


def quat_yaw_deg(q):
    x, y, z, w = q
    return math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
