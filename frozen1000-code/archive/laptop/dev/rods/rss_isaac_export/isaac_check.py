"""The Isaac gate: load an exported bundle in Isaac Sim's PhysX and let it rest.

Run with Isaac Sim's python on an RTX GPU host (EgoInfinity's env:
``/root/autodl-tmp/isaac`` or wherever ``deploy/gpu_setup.sh`` put it)::

    <isaac python> isaac_check.py <out_dir> [--seconds 1.5] [--gpu N]

Same contract as EgoInfinity's native check: the stage is opened, attached to
PhysX directly (no timeline, no async stage events) and stepped at the stage's
own rate. It passes when PhysX parses every rigid body and articulation, every
body starts where the RoboSimStudio sim had it, and after ``--seconds`` nothing
is non-finite and nothing has wandered. Writes ``isaac_check.json`` and exits
non-zero on failure. Console ``[Error] [omni.physx...]`` lines are collected by
the caller from this process's output (``batch`` does this).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

POSE_TOL_M = 5e-3
REST_TOL_M = 2e-2
ROPE_REST_TOL_M = 5e-2  # a hanging cable keeps sagging a little when a different solver takes it over
DEFORM_DROP_TOL_M = 5e-2
# Near pass: a scene that misses a tolerance by at most this factor still passes, marked "tolerance": "relaxed"
# (strict_ok False) so it can be told apart. Anything further off fails.
RELAX = 1.5
NEAR = 0.8  # "near the bar": at least this share of the relaxed tolerance (reported, never failed on)


def score(report: dict, rigid_ok, deform_ok, anything: bool) -> dict:
    """Strict verdict, and the near-pass verdict with every tolerance times RELAX."""
    strict = rigid_ok(1.0) and deform_ok(1.0) and anything
    relaxed = rigid_ok(RELAX) and deform_ok(RELAX) and anything
    return {"rigid_ok": rigid_ok(1.0 if strict else RELAX), "deformables_ok": deform_ok(1.0 if strict else RELAX),
            "strict_ok": strict, "ok": relaxed, "tolerance": "strict" if strict else ("relaxed" if relaxed else "fail"),
            "relax_factor": RELAX}


def rescore(report: dict) -> dict:
    """Re-judge a written isaac_check.json from its numbers (no simulation), e.g. after a tolerance change."""
    if report.get("error") or "max_rest_drift_m" not in report:
        return report
    n_b, n_p = report.get("rigid_bodies_in_stage", 0), report.get("rigid_bodies_parsed_by_physx", 0)
    pose = report.get("max_start_pose_error_m")
    pose = float("nan") if pose is None else pose
    deform = report.get("deformables", [])

    def rigid_ok(k):
        return (n_p == n_b and math.isfinite(pose) and pose < POSE_TOL_M * k and report.get("finite", False)
                and report["max_rest_drift_m"] < REST_TOL_M * k
                and report.get("max_rope_drift_m", 0.0) < ROPE_REST_TOL_M * k) if n_b else True

    def deform_ok(k):
        return all(d["finite"] and (d["simulated"] or d.get("fully_pinned")) and d["lowest_point_drop_m"] < DEFORM_DROP_TOL_M * k
                   for d in deform)

    return {**report, **score(report, rigid_ok, deform_ok, bool(n_b or deform))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--seconds", type=float, default=1.5)
    ap.add_argument("--gpu", type=int, default=None)
    a = ap.parse_args(argv)
    out_dir = Path(a.out_dir).resolve()
    manifest = json.loads((out_dir / "manifest.json").read_text())

    config = {"headless": True}
    if a.gpu is not None:
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
    from isaacsim import SimulationApp

    app = SimulationApp(config)
    report: dict = {"stage": str(out_dir / manifest["stage"])}
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from pxr import Usd, UsdPhysics, UsdUtils

        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        stage = Usd.Stage.Open(str(out_dir / manifest["stage"]))
        bodies = [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
        deformables = [p for p in stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas()]

        def deformable_points() -> dict:
            out = {}
            for p in deformables:
                pts = p.GetAttribute("points").Get()
                if pts is not None:
                    out[str(p.GetPath())] = [tuple(map(float, v)) for v in pts]
            return out

        deform_start = deformable_points()
        roots = [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
        stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        sim.attach_stage(stage_id)

        def poses() -> dict[str, list[float]]:
            out = {}
            for b in bodies:
                tf = physx.get_rigidbody_transformation(b)
                if tf and tf.get("ret_val"):
                    out[b] = [float(v) for v in tf["position"]]
            return out

        hz = float(manifest.get("physics_hz") or 120)
        dt, t = 1.0 / hz, 0.0
        sim.simulate(dt, t)
        sim.fetch_results()
        t += dt
        start = poses()
        want = manifest.get("body_poses_xyz_xyzw", {})
        pose_err = sorted(
            ((math.dist(start[b], want[b][:3]), b) for b in start if b in want), reverse=True
        )
        for _ in range(int(a.seconds * hz)):
            sim.simulate(dt, t)
            sim.fetch_results()
            t += dt
        end = poses()
        # Deformables: PhysX writes simulated points back to the stage. One that fell through its support or
        # blew up shows as a big drop of its lowest point or non-finite points; one PhysX ignored never moves.
        deform_end = deformable_points()
        deform_report = []
        for path, p0 in deform_start.items():
            p1 = deform_end.get(path, p0)
            fin = all(math.isfinite(c) for v in p1 for c in v)
            moved = max((math.dist(a, b) for a, b in zip(p0, p1)), default=0.0)
            drop = (min(v[2] for v in p0) - min(v[2] for v in p1)) if fin and p0 else float("nan")
            deform_report.append({"prim": path, "points": len(p0), "finite": fin, "max_point_motion_m": round(moved, 5),
                                  "lowest_point_drop_m": round(drop, 5), "simulated": moved > 1e-7})
        report["deformables"] = deform_report
        pinned = set(manifest.get("fully_pinned_deformables", []))
        for d in deform_report:
            d["fully_pinned"] = d["prim"] in pinned  # held in place on purpose: not moving is right
        def _deform_ok(k):
            return all(d["finite"] and (d["simulated"] or d["fully_pinned"]) and d["lowest_point_drop_m"] < DEFORM_DROP_TOL_M * k
                       for d in deform_report)
        finite = all(all(math.isfinite(v) for v in p) for p in end.values())
        rope = set(manifest.get("rope_bodies", []))
        drift = sorted(((math.dist(end[b], start[b]), b) for b in end if b in start and b not in rope), reverse=True)
        rope_drift = sorted(((math.dist(end[b], start[b]), b) for b in end if b in start and b in rope), reverse=True)
        sim.detach_stage()
        max_pose = pose_err[0][0] if pose_err else float("nan")
        max_drift = drift[0][0] if drift else 0.0
        report.update(
            rigid_bodies_in_stage=len(bodies),
            rigid_bodies_parsed_by_physx=len(start),
            articulation_roots=roots,
            max_start_pose_error_m=max_pose,
            worst_pose=[{"body": b, "err_m": round(e, 5)} for e, b in pose_err[:5]],
            finite=finite,
            seconds=a.seconds,
            max_rest_drift_m=max_drift,
            worst_drift=[{"body": b, "drift_m": round(d, 5)} for d, b in drift[:5]],
        )
        max_rope = rope_drift[0][0] if rope_drift else 0.0
        report["max_rope_drift_m"] = max_rope
        # Every body past the relaxed bar (not just the worst five): how much of the scene failed, for the runner's
        # repair-or-rebuild decision and for the repair agent's report. A NaN drift counts as over.
        over = [(d, b) for d, b in drift if not d < REST_TOL_M * RELAX]
        over += [(d, b) for d, b in rope_drift if not d < ROPE_REST_TOL_M * RELAX]
        over_pose = [(e, b) for e, b in pose_err if not e < POSE_TOL_M * RELAX]
        # Bodies just under the relaxed bar: a pile settling as a group shows as a few over the bar and many just
        # under it (019fe3dc's chainmail: one ring at 30.0 mm, the next four at 27.8-28.1 mm); a repair told only of
        # the one over the bar fixes it and another crosses next time.
        near = [(d, b) for d, b in drift if math.isfinite(d) and REST_TOL_M * RELAX * NEAR <= d < REST_TOL_M * RELAX]
        near += [(d, b) for d, b in rope_drift
                 if math.isfinite(d) and ROPE_REST_TOL_M * RELAX * NEAR <= d < ROPE_REST_TOL_M * RELAX]
        report.update(
            n_bodies_measured=len(drift) + len(rope_drift),
            n_bodies_over_rest_tol=len(over),
            n_bodies_near_rest_tol=len(near),
            n_bodies_over_pose_tol=len(over_pose),
            rest_failures=[{"body": b, "drift_m": round(d, 5) if math.isfinite(d) else None} for d, b in over[:200]],
            rest_near_failures=[{"body": b, "drift_m": round(d, 5)} for d, b in sorted(near, reverse=True)[:100]],
            pose_failures=[{"body": b, "err_m": round(e, 5)} for e, b in over_pose[:50]],
        )
        def _rigid_ok(k):
            return (len(start) == len(bodies) and bool(pose_err) and max_pose < POSE_TOL_M * k and finite
                    and max_drift < REST_TOL_M * k and max_rope < ROPE_REST_TOL_M * k) if bodies else True

        report.update(score(report, _rigid_ok, _deform_ok, bool(bodies or deform_report)))
    except Exception as exc:  # noqa: BLE001 - the report is the product
        report.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    (out_dir / "isaac_check.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    app.close()
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
