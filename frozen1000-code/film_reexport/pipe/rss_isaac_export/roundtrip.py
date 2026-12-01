"""Round-trip check: re-import an exported stage with Newton's own UsdPhysics importer.

Independent of the exporter's code path. Two gates:

1. **Pose:** the joint states the stage stores, run through forward kinematics
   on the *imported* joint frames and axes, must put every body where the
   original sim had it (``manifest.json`` ``body_poses_xyz_xyzw``). This is what
   catches a wrong joint frame, axis, sign or unit.
2. **Rest:** stepped for ``--seconds`` under the stage's own drives, gravity
   and gravity switches, nothing may blow up and nothing should wander.

    python -m rss_isaac_export.roundtrip <out_dir> [--seconds 1.0]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

POSE_TOL_M = 2e-3
REST_TOL_M = 2e-2
# A rod's capsules (manifest "rope_bodies") get isaac_check's rope tolerance: a cable lying on a cloth or hanging
# off an edge keeps sagging a little under another solver, and here the deformables it may rest on are switched off
# (019fe15a: a phone cable on the table cover sagged 2.7 cm with the cover gone).
ROPE_REST_TOL_M = 5e-2


def _joint_states(stage_file: Path, labels: list[str]) -> dict[str, float]:
    from pxr import Usd

    stage = Usd.Stage.Open(str(stage_file))
    out: dict[str, float] = {}
    for label in labels:
        prim = stage.GetPrimAtPath(label) if label.startswith("/") else None
        if not prim:
            continue
        for tok, conv in (("angular", math.radians), ("linear", float)):
            attr = prim.GetAttribute(f"state:{tok}:physics:position")
            if attr and attr.HasAuthoredValue():
                out[label] = conv(float(attr.Get()))
    return out


def _gravity_off(stage_file: Path) -> set[str]:
    from pxr import Usd

    stage = Usd.Stage.Open(str(stage_file))
    return {
        str(p.GetPath())
        for p in stage.Traverse()
        if p.GetAttribute("physxRigidBody:disableGravity") and p.GetAttribute("physxRigidBody:disableGravity").Get()
    }


def _rod_chains_as_articulations(stage_file: Path, hz: float):
    """The stage, with each exported rod chain made an articulation for Newton, in the session layer only.

    A rod is plain rigid capsules on maximal-coordinate joints, as PhysX wants it; Newton's importer refuses joints
    outside an articulation ("orphan joints") and MuJoCo steps a tree. So, for this check alone, the chain's Xform
    (``rss:rod_chain``) gets ``ArticulationRootAPI``, and the joints that would close a cycle or tie the chain to
    something outside it (a band's closing joint, an anchor, a join; ``rss:rod_loop``) are excluded from it: Newton
    keeps them as loop joints, which MuJoCo holds as equality constraints (but see the start clamp below). The file
    on disk is not touched.
    Each rod joint also gets a rotor inertia (``newton:armature``) of ``k dt^2``: MuJoCo integrates a joint spring
    explicitly, and on a band's capsules (tens of milligrams, a twist inertia of 1e-10 kg m^2) the springs ring at
    k/I ~ 1e7 /s^2; the armature keeps k/(I+A) dt^2 <= 1. PhysX has no armature on a maximal-coordinate joint, so
    this is the check's alone. Returns the path when the stage has no rod chain."""
    from pxr import Sdf, Usd, UsdPhysics

    stage = Usd.Stage.Open(str(stage_file))
    chains = [p for p in stage.Traverse() if p.GetCustomDataByKey("rss:rod_chain")]
    if not chains:
        return str(stage_file)
    stage.SetEditTarget(stage.GetSessionLayer())
    for p in chains:
        UsdPhysics.ArticulationRootAPI.Apply(p)
        for j in Usd.PrimRange(p):
            # A rod joint's rotations are free in USD (no LimitAPI: driven, not limited), but Newton's importer makes
            # a DOF only of an axis with a LimitAPI and locks the rest: every rod came in as one rigid piece. Say
            # "unlimited" explicitly, for Newton.
            if j.IsA(UsdPhysics.Joint) and j.GetTypeName() == "PhysicsJoint":
                for tok in ("rotX", "rotY", "rotZ"):
                    if not j.HasAPI(UsdPhysics.LimitAPI, tok):
                        lim = UsdPhysics.LimitAPI.Apply(j, tok)
                        lim.CreateLowAttr(float("-inf"))
                        lim.CreateHighAttr(float("inf"))
                ks = [UsdPhysics.DriveAPI(j, tok).GetStiffnessAttr().Get() or 0.0 for tok in ("rotX", "rotY", "rotZ")]
                k = max(ks) * 180.0 / math.pi  # per degree -> N m/rad
                j.CreateAttribute("newton:armature", Sdf.ValueTypeNames.Float).Set(float(k / hz ** 2))
    for p in stage.Traverse():
        if p.GetCustomDataByKey("rss:rod_loop") and p.IsA(UsdPhysics.Joint):
            UsdPhysics.Joint(p).CreateExcludeFromArticulationAttr(True)
    # A rod clamped at its start: that clamp is the chain's root joint (fixed to the world), in the tree, as a robot's
    # base is. Left a loop joint, Newton hands it to MuJoCo as a weld equality on a free-floating chain, and those
    # welds did not hold: the CircuitBreaker twin's 17 cables (clamped at both ends) slid 1-59 cm in 1 s; rooted,
    # they moved 2 mm. A clamp at the end alone stays a loop weld (the chain is rooted at its start capsule).
    for p in chains:
        start = p.GetChild("anchor_start")
        if start and start.IsA(UsdPhysics.Joint):
            UsdPhysics.Joint(start).CreateExcludeFromArticulationAttr(False)
    return stage


def roundtrip(out_dir: str | Path, seconds: float = 1.0) -> dict:
    import newton

    out_dir = Path(out_dir)
    manifest = json.loads((out_dir / "manifest.json").read_text())
    stage_file = out_dir / manifest["stage"]
    builder = newton.ModelBuilder(up_axis=newton.Axis.Z)
    # So the model carries MuJoCo's per-body gravcomp for the gravity switches below.
    newton.solvers.SolverMuJoCo.register_custom_attributes(builder)
    # A screw's threaded joints in the stage are PhysX's (a carrier body on a prismatic, a revolute, a
    # rack-and-pinion): no Newton tree has them, and RoboSimStudio holds a screw with weld rows instead. The
    # carrier is skipped, and with it every joint on it; the screw's seated weld is read like any join's.
    carriers = [
        str(((d.get("params") or {}).get("carrier") or {}).get("body") or "")
        for d in manifest.get("mechanisms", []) or []
    ]
    ignore = [re.escape(c) + "($|/)" for c in carriers if c]
    hz = float(manifest.get("physics_hz") or 500)
    source = _rod_chains_as_articulations(stage_file, hz)
    rods = not isinstance(source, str)
    # Deformables are OmniPhysics deformable bodies, which Newton's importer reads as static mesh colliders -- and
    # MuJoCo refuses a flat one (a label, a sheet: "planar mesh collider"). This gate is the rigid stage's; the
    # deformables are isaac_check's. They are switched off in the session layer (the file is not touched), with the
    # attachments that hold them; ``ignore_paths`` does not reach a collider that is on no body.
    from pxr import Usd

    stage = source if rods else Usd.Stage.Open(str(stage_file))
    stage.SetEditTarget(stage.GetSessionLayer())
    deformables = []
    for prim in list(stage.Traverse()):
        listed = prim.GetMetadata("apiSchemas")
        schemas = list(listed.GetAddedOrExplicitItems()) if listed else []
        if "OmniPhysicsDeformableBodyAPI" in schemas or prim.GetTypeName().startswith("OmniPhysicsVtx"):
            deformables.append(str(prim.GetPath()))
    for path in deformables:
        stage.GetPrimAtPath(path).SetActive(False)
    # A screw's seated weld is exported split for PhysX (seated_0 a revolute about the axis + seated_1 a D6 twist
    # lock carrying the crack torque, so PhysX cracks it on the axial torque only). RoboSimStudio holds a seated screw
    # with one weld; read it back as one here: seated_0 a FixedJoint weld equality, seated_1 left out (session layer).
    split = 0
    for d in manifest.get("mechanisms", []) or []:
        js = (((d.get("states") or {}).get("seated") or {}).get("joints") or []) if d.get("type") == "screw" else []
        if len(js) < 2:
            continue
        p0 = stage.GetPrimAtPath(js[0])
        if not p0:
            continue
        p0.SetTypeName("PhysicsFixedJoint")
        p0.AddAppliedSchema("MjcEqualityWeldAPI")
        for j in js[1:]:
            if stage.GetPrimAtPath(j):
                stage.GetPrimAtPath(j).SetActive(False)
        split += 1
    source = stage if (rods or deformables or split) else str(stage_file)
    builder.add_usd(source, collapse_fixed_joints=False, **({"ignore_paths": ignore} if ignore else {}))
    model = builder.finalize(device="cpu")

    jlabels = list(getattr(model, "joint_label", None) or getattr(model, "joint_key", []))
    blabels = list(getattr(model, "body_label", None) or getattr(model, "body_key", []))
    states = _joint_states(stage_file, jlabels)
    q = model.joint_q.numpy().copy()
    q_start = model.joint_q_start.numpy()
    jt = model.joint_type.numpy()
    body_q_usd = model.body_q.numpy().copy()
    for j, label in enumerate(jlabels):
        if label in states:
            q[q_start[j]] = states[label]
        elif int(jt[j]) == int(newton.JointType.FREE):
            c = int(model.joint_child.numpy()[j])
            q[q_start[j]:q_start[j] + 7] = body_q_usd[c]
    model.joint_q.assign(q)
    state0, state1 = model.state(), model.state()
    newton.eval_fk(model, model.joint_q, model.joint_qd, state0)
    fk = state0.body_q.numpy().copy()

    # Gate 1: FK from stored joint states vs the original sim's poses.
    want = manifest.get("body_poses_xyz_xyzw", {})
    pose_err = []
    for i, label in enumerate(blabels):
        if label in want:
            pose_err.append((float(np.linalg.norm(fk[i, :3] - np.asarray(want[label][:3]))), label))
    pose_err.sort(reverse=True)
    max_pose = pose_err[0][0] if pose_err else float("nan")

    # Gravity switches: Newton's MuJoCo solver honours gravcomp.
    off = _gravity_off(stage_file)
    gc_applied = 0
    if off and hasattr(model, "mujoco") and hasattr(model.mujoco, "gravcomp"):
        gc = model.mujoco.gravcomp.numpy()
        for i, label in enumerate(blabels):
            if label in off:
                gc[i] = 1.0
                gc_applied += 1
        model.mujoco.gravcomp.assign(gc)

    # Gate 2: rest under the stage's own drives.
    control = model.control()
    if hasattr(control, "joint_target_q") and control.joint_target_q is not None:
        pass  # targets come from the imported drives
    # Generous buffers: MuJoCo drops contacts past nconmax silently, and a
    # crowded twin (shelves of stock) then falls through its own table.
    # multiccd as RoboSimStudio uses it: flat cylinder stacks need several contact points.
    # A rod chain is a deep tree of light capsules (up to 24 links, three hinges each, a twist inertia 1e-2..1e-3
    # of the bend one). MuJoCo-Warp (float32) went non-finite on one: an air hose at its first floor contact (step
    # 11), and with no contact, no springs and no armature in free fall (step 5); only an armature 1e4 times the
    # k dt^2 one kept it finite. Its CG solver kept the hose but threw a relay 2e8 m. MuJoCo's own C solver (double)
    # steps every rod stage tried at rest, so it is used when the stage has rods; a stage without keeps the check it
    # always had.
    # MuJoCo's scratch arena is sized from the model alone (~13 MB for a small one): scenes with many contacts
    # aborted the check in native code ("pushPairArena: arena too small", "mj_stackAlloc: stack overflow at
    # mj_narrowphase") while Isaac passed them strict. 256 MB of arena, set only where the spec left it unset.
    import mujoco

    if not getattr(mujoco.MjSpec.compile, "_rss_arena", False):
        _compile = mujoco.MjSpec.compile

        def _compile_with_arena(self, *args, **kwargs):
            if getattr(self, "memory", -1) in (-1, 0, None):
                self.memory = 256 * 1024 * 1024
            return _compile(self, *args, **kwargs)

        _compile_with_arena._rss_arena = True
        mujoco.MjSpec.compile = _compile_with_arena
    solver = newton.solvers.SolverMuJoCo(model, nconmax=8192, njmax=16384, enable_multiccd=True,
                                         **({"use_mujoco_cpu": True} if rods else {}))
    dt = 1.0 / hz
    for _ in range(int(seconds * hz)):
        state0.clear_forces()
        # MuJoCo finds its own contacts (use_mujoco_contacts): Newton's are not read. On a rod stage they were most
        # of the time (94 bands: 1.7 s a step on the CPU), so they are skipped there.
        contacts = None if rods else model.collide(state0)
        solver.step(state0, state1, control, contacts, dt)
        state0, state1 = state1, state0
    end = state0.body_q.numpy()
    finite = bool(np.isfinite(end).all())
    drift = np.linalg.norm(end[:, :3] - fk[:, :3], axis=1) if len(end) else np.zeros(0)
    rope = set(manifest.get("rope_bodies", []))
    is_rope = np.array([label in rope for label in blabels], bool) if len(blabels) == len(drift) else np.zeros(len(drift), bool)
    worst = sorted(zip(drift.tolist(), blabels), reverse=True)[:5]
    rigid = drift[~is_rope] if len(drift) else drift
    max_drift = float(rigid.max()) if len(rigid) else 0.0
    max_rope = float(drift[is_rope].max()) if is_rope.any() else 0.0
    rest_ok = finite and max_drift < REST_TOL_M and max_rope < ROPE_REST_TOL_M
    return {
        "bodies": int(model.body_count),
        "ignored_mechanism_carriers": [c for c in carriers if c],
        "ignored_deformables_and_attachments": deformables,
        "joints": int(model.joint_count),
        "shapes": int(model.shape_count),
        "joint_states_read": len(states),
        "bodies_compared": len(pose_err),
        "max_pose_error_m": max_pose,
        "worst_pose": [{"body": n, "err_m": round(e, 6)} for e, n in pose_err[:5]],
        "gravity_off_bodies": len(off),
        "gravcomp_applied_in_check": gc_applied,
        "finite": finite,
        "seconds": seconds,
        "mujoco": "C, double (rod chains)" if rods else "warp",
        "max_rest_drift_m": max_drift,
        "max_rope_drift_m": max_rope,
        "worst_drift": [{"body": n, "drift_m": round(d, 5)} for d, n in worst],
        "pose_ok": bool(pose_err) and max_pose < POSE_TOL_M,
        "rest_ok": rest_ok,
        "ok": bool(pose_err) and max_pose < POSE_TOL_M and rest_ok,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--seconds", type=float, default=1.0)
    a = ap.parse_args(argv)
    r = roundtrip(a.out_dir, a.seconds)
    (Path(a.out_dir) / "roundtrip.json").write_text(json.dumps(r, indent=2))
    print(json.dumps(r, indent=2))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
