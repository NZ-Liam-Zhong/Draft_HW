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
    # Deformables are OmniPhysics deformable bodies, which Newton's importer reads as static mesh colliders -- and
    # MuJoCo refuses a flat one (a label, a sheet: "planar mesh collider"). This gate is the rigid stage's; the
    # deformables are isaac_check's. They are switched off in the session layer (the file is not touched), with the
    # attachments that hold them; ``ignore_paths`` does not reach a collider that is on no body.
    from pxr import Usd

    stage = Usd.Stage.Open(str(stage_file))
    stage.SetEditTarget(stage.GetSessionLayer())
    deformables = []
    for prim in list(stage.Traverse()):
        listed = prim.GetMetadata("apiSchemas")
        schemas = list(listed.GetAddedOrExplicitItems()) if listed else []
        if "OmniPhysicsDeformableBodyAPI" in schemas or prim.GetTypeName().startswith("OmniPhysicsVtx"):
            deformables.append(str(prim.GetPath()))
    for path in deformables:
        stage.GetPrimAtPath(path).SetActive(False)
    source = stage if deformables else str(stage_file)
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
    solver = newton.solvers.SolverMuJoCo(model, nconmax=8192, njmax=16384, enable_multiccd=True)
    hz = float(manifest.get("physics_hz") or 500)
    dt = 1.0 / hz
    for _ in range(int(seconds * hz)):
        state0.clear_forces()
        contacts = model.collide(state0)
        solver.step(state0, state1, control, contacts, dt)
        state0, state1 = state1, state0
    end = state0.body_q.numpy()
    finite = bool(np.isfinite(end).all())
    drift = np.linalg.norm(end[:, :3] - fk[:, :3], axis=1) if len(end) else np.zeros(0)
    worst = sorted(zip(drift.tolist(), blabels), reverse=True)[:5]
    max_drift = float(drift.max()) if len(drift) else 0.0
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
        "max_rest_drift_m": max_drift,
        "worst_drift": [{"body": n, "drift_m": round(d, 5)} for d, n in worst],
        "pose_ok": bool(pose_err) and max_pose < POSE_TOL_M,
        "rest_ok": finite and max_drift < REST_TOL_M,
        "ok": bool(pose_err) and max_pose < POSE_TOL_M and finite and max_drift < REST_TOL_M,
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
