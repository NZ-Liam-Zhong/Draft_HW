"""Snap / join / plug welds held by a FORCE-CAPPED drive instead of a PhysX ``breakForce`` (load time, in memory).

Why (root cause, 2026-11-29, snapdbg): the exporter writes a rigid-rigid snap as a ``PhysicsFixedJoint`` with
``physics:breakForce`` = the snap's rated strength. PhysX tests that limit against the weld's constraint impulse of ONE
solver step divided by dt. A rigid weld has no give, so any momentum the weld has to pass on in a step (a part landing
on the table, a contact tick) reads as impulse / dt: at 500 Hz an 18 N snap breaks once its hanging side changes
momentum by 18 N x 0.002 s = 0.036 N s in a step -- a 0.58 kg sub-assembly dropped 0.2 mm -- although the same joint
holds a steady 17 N pull. The rating is a FORCE the snap holds over its release travel, not an impulse-per-step limit.

Here, before PhysX parses the stage, each such weld becomes what the exporter already writes for a snap inside one
articulation (usd_export._mechanisms, the CATCH law, 2026-11-13) and for a tape snap's shear axes: a D6 joint whose
linear axes are free and driven to the mated place by a spring that saturates at the rated force within ``SAT_M``
(1 mm), with no ``breakForce``. It holds any load under the rating (give <= 1 mm), absorbs an impact by slipping a
fraction of a millimetre, and under a pull above the rating it slides off; the mechanism runtime
(level2/mech_runtime._Unit) frees it once the parts are ``release_pos_tol_m`` apart, exactly as it frees a catch.
Rotation: locked when the mechanism has no break torque (as the weld was), else driven and capped at the break torque.

Nothing is written to disk: the released scene.usda is not edited. The manifest descriptor (in memory) gets
``params.catch`` so the runtime releases it on rotation too when a break torque is set.
"""
from __future__ import annotations

import math

__version__ = "1.1.0"
SAT_M = 0.001        # the linear hold saturates at the rated force within this give (usd_export's catch: 1 mm)
SAT_DEG = 0.5        # the angular hold, when a break torque is set (usd_export's catch: 0.5 deg)
DAMP = 0.05          # angular damping = DAMP x stiffness (usd_export's catch); linear fallback when no mass is known
ZETA = 1.0           # linear damping ratio on the pair's reduced mass (critical). The catch's 0.05 k is ~8x critical on a
                     # 0.2 kg part; with it a pull ramped past the rating separated late (18 N snap: at 32 N on a 10 N/s
                     # ramp). Critical: the same snap carrying 5.7 N of parts let go at 24.8 N (rating + weight).
TYPES = ("snap", "join", "plug")


def _finite(v):
    try:
        return v is not None and math.isfinite(float(v)) and float(v) > 0.0
    except (TypeError, ValueError):
        return False


def soften_snap_welds(stage, manifest: dict) -> dict:
    """Convert every rigid snap / join / plug weld that PhysX would break at ``breakForce`` / ``breakTorque``.
    Call after the start state (goal) is applied and BEFORE ``attach_stage``. -> {mechanism: what was done}."""
    from pxr import UsdPhysics

    out: dict = {}
    for d in manifest.get("mechanisms") or []:
        name = d.get("name")
        if d.get("type") not in TYPES:
            continue
        params = d.get("params") or {}
        if params.get("catch") or params.get("points") or params.get("soft") or params.get("attachments"):
            continue  # already a catch; a seal's strips; a deformable's patch
        brk = d.get("break") or {}
        trig = next(iter((d.get("triggers") or {}).values()), {}) or {}
        joined = brk.get("from_state") or trig.get("to_state")
        joints = ((d.get("states") or {}).get(joined) or {}).get("joints") or []
        if len(joints) != 1 or not trig:
            continue  # nothing would free it again (no trigger tolerances): left as exported
        prim = stage.GetPrimAtPath(joints[0])
        if not prim or not prim.IsA(UsdPhysics.FixedJoint):
            continue  # a tape snap's D6, a catch, a rod plug: left as exported
        joint = UsdPhysics.Joint(prim)

        def limit(attr, key, descr):
            # the physical limit: customData when the exporter scaled the authored one for an articulation link
            # (_articulation_break_limits), else the descriptor's, else the authored attribute
            v = prim.GetCustomDataByKey(key)
            if not _finite(v):
                v = descr
            if not _finite(v):
                v = attr.Get() if attr and attr.HasAuthoredValue() else None
            return float(v) if _finite(v) else None

        f_cap = limit(joint.GetBreakForceAttr(), "rss:break_force_n", brk.get("force"))
        t_cap = limit(joint.GetBreakTorqueAttr(), "rss:break_torque_nm", brk.get("torque"))
        if f_cap is None:
            continue  # no rated force: PhysX never breaks it on force; left as exported
        def mass(rel):
            t = rel.GetTargets()
            bp = stage.GetPrimAtPath(t[0]) if t else None
            if not bp or not bp.HasAPI(UsdPhysics.RigidBodyAPI):
                return None  # the world
            a = UsdPhysics.MassAPI(bp).GetMassAttr()
            v = a.Get() if a and a.HasAuthoredValue() else None
            return float(v) if _finite(v) else 0.0

        m0, m1 = mass(joint.GetBody0Rel()), mass(joint.GetBody1Rel())
        ms = [m for m in (m0, m1) if m is not None]
        m_red = (1.0 / sum(1.0 / m for m in ms)) if ms and all(m > 0.0 for m in ms) else None
        prim.SetTypeName("PhysicsJoint")  # a D6: every axis free unless limited below
        inf = float("inf")
        joint.CreateBreakForceAttr().Set(inf)
        joint.CreateBreakTorqueAttr().Set(inf)
        for axis in ("transX", "transY", "transZ"):
            k = f_cap / SAT_M
            dr = UsdPhysics.DriveAPI.Apply(prim, axis)
            dr.CreateTypeAttr("force")
            dr.CreateStiffnessAttr(float(k))
            c_lin = 2.0 * ZETA * math.sqrt(k * m_red) if m_red else DAMP * k
            dr.CreateDampingAttr(float(c_lin))
            dr.CreateMaxForceAttr(float(f_cap))
            dr.CreateTargetPositionAttr(0.0)
        for axis in ("rotX", "rotY", "rotZ"):
            if t_cap is None:
                lim = UsdPhysics.LimitAPI.Apply(prim, axis)
                lim.CreateLowAttr(1.0)
                lim.CreateHighAttr(-1.0)  # low > high: locked, as the weld was
                continue
            k = t_cap / SAT_DEG  # angular stiffness is per degree
            dr = UsdPhysics.DriveAPI.Apply(prim, axis)
            dr.CreateTypeAttr("force")
            dr.CreateStiffnessAttr(float(k))
            dr.CreateDampingAttr(float(DAMP * k))
            dr.CreateMaxForceAttr(float(t_cap))
            dr.CreateTargetPositionAttr(0.0)
        prim.SetCustomDataByKey("rss:catch", True)
        prim.SetCustomDataByKey("rss:snap_hold", __version__)
        if t_cap is not None:  # the runtime's cue to free it on rotation too (a catch gives way by turning)
            rt = float(trig.get("rot_tol_rad") or 0.05)
            d.setdefault("params", {})["catch"] = {
                "kind": "d6_drive", "joint": joints[0], "break_force_n": f_cap, "break_torque_nm": t_cap,
                "rot_release_rad": max(0.05, 2 * rt), "note": "snap weld held by a capped drive (snap_hold, load time)"}
        out[name] = {"joint": joints[0], "hold_force_n": f_cap, "hold_torque_nm": t_cap,
                     "stiffness_n_per_m": f_cap / SAT_M, "damping_n_s_per_m": round(c_lin, 4),
                     "reduced_mass_kg": None if m_red is None else round(m_red, 6), "rotation": "locked" if t_cap is None else "capped drive"}
    return out


def coulomb_joint_friction(stage, manifest: dict) -> dict:
    """A passive articulation joint's friction as a load-independent Coulomb effort (PhysxJointAxisAPI), not the legacy
    ``physxJoint:jointFriction`` coefficient.

    Why (2026-11-29, snapdbg, 019feb3f's drill direction_switch): the exporter turns a joint's MuJoCo ``frictionloss``
    (a constant force / torque: 0.2 N on the 6 g switch) into ``physxJoint:jointFriction`` = frictionloss / (load mass x g)
    (3.4), expecting PhysX to multiply it by the joint's load. Measured in Isaac Sim 6.2 the switch, kicked to 28 mm/s by
    a landing, coasted 3.4 mm against its 0.05 N s/m damper alone (stopping distance v m / c = 3.36 mm): the friction it
    got was < 0.001 N, not 0.2 N (the coefficient x 100 held it). With no detent spring either (drive stiffness 0),
    nothing holds a switch, slider or lid where the goal put it.

    Here, before PhysX parses the stage, every joint with a ``frictionloss`` in ``manifest.joint_friction_coefficients``
    that is PASSIVE (no drive, or a drive with zero stiffness: a robot's position-held joints are left alone) gets
    ``physxJointAxis:<linear|angular>:staticFrictionEffort`` = ``dynamicFrictionEffort`` = frictionloss (N or N m) and
    its legacy coefficient is set to 0. In memory only. -> {joint path: effort}."""
    from pxr import UsdPhysics

    out: dict = {}
    paths = manifest.get("joints") or {}
    for key, rec in (manifest.get("joint_friction_coefficients") or {}).items():
        loss = (rec or {}).get("frictionloss")
        path = paths.get(key)
        if not _finite(loss) or not path:
            continue
        prim = stage.GetPrimAtPath(path)
        if not prim:
            continue
        if prim.IsA(UsdPhysics.PrismaticJoint):
            inst = "linear"
        elif prim.IsA(UsdPhysics.RevoluteJoint):
            inst = "angular"
        else:
            continue
        drv = UsdPhysics.DriveAPI.Get(prim, inst)
        k = drv.GetStiffnessAttr().Get() if drv and drv.GetStiffnessAttr() else None
        if _finite(k):
            continue  # held by a position drive (a robot joint): left as exported
        from pxr import Sdf
        prim.AddAppliedSchema(f"PhysxJointAxisAPI:{inst}")
        for name in ("staticFrictionEffort", "dynamicFrictionEffort"):
            prim.CreateAttribute(f"physxJointAxis:{inst}:{name}", Sdf.ValueTypeNames.Float, custom=False).Set(float(loss))
        legacy = prim.GetAttribute("physxJoint:jointFriction")
        if legacy:
            out[str(path)] = {"friction_effort": float(loss), "legacy_coefficient_was": legacy.Get()}
            legacy.Set(0.0)
        else:
            out[str(path)] = {"friction_effort": float(loss), "legacy_coefficient_was": None}
    return out
