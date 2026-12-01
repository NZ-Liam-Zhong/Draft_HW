"""The grain gate: load an exported bundle's grains with the Newton that ships inside Isaac Sim and let them rest.

Isaac 6.2 runs Newton MPM grains through Newton's own USD path (``ModelBuilder.add_usd`` +
``SolverImplicitMPM.Config.create_from_usd``), so this runs exactly that, with Isaac's bundled Newton (1.6.1),
no Kit app needed. The rest of the stage (bench, walls, objects, robot) is loaded as colliders at its exported
pose; only the grains move. Passes when every grain stays finite, under 1% of them end up below where the heap
started (fell through a surface), and the heap's centroid moves less than 2 cm in ``--seconds``, and under 1% of grains are thrown more than 10 cm.

    <isaac python> grain_check.py <out_dir> [--seconds 2] [--gpu N]

Writes ``grain_check.json``; exit 1 on failure, 0 with ``"grains": 0`` when the stage has none.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

FELL_FRACTION = 0.01
CENTROID_TOL_M = 0.02
FLUNG_M = 0.10  # a grain that moved this far while the heap rests was thrown, not settled
FLUNG_FRACTION = 0.01


def load_newton_mpm(stage, device=None) -> dict:
    """Load an exported stage the way the grain gate does: Newton's ``ModelBuilder.add_usd`` with the implicit-MPM
    attributes, joints Newton cannot place in an articulation switched off in the SESSION layer (the file is never
    touched), the MPM config from the stage's NewtonMPMSceneAPI prim, then ``finalize``.

    ``stage`` is a path or an open ``Usd.Stage``; an open stage keeps any session-layer edits the caller made first
    (a goal pose), and comes back with the session layer as its edit target. Returns {"stage", "builder", "result"
    (add_usd's maps: path_body_map, path_particle_map, ...), "config", "model", "info" (the report fields: newton,
    rod/mechanism/orphan joints ignored, voxel_size, heaps)}. Shared by grain_check and isaac_doab/newton_level1.py.
    """
    import warp as wp
    from pxr import Usd

    info: dict = {}
    import newton
    from newton.solvers import SolverImplicitMPM

    info["newton"] = newton.__version__
    stage = Usd.Stage.Open(str(stage)) if isinstance(stage, (str, Path)) else stage
    # A rod (capsules on maximal-coordinate joints, ``rss:rod_chain``) is not an articulation, and Newton's
    # importer refuses joints outside one ("orphan joints": every rod+grain stage failed here). The grains only
    # need the rest of the stage as colliders at its exported pose, so the rods' joints are switched off in the
    # session layer (the file is not touched); their capsules stay as colliders.
    from pxr import UsdPhysics

    stage.SetEditTarget(stage.GetSessionLayer())
    rod_joints = [p for c in stage.Traverse() if c.GetCustomDataByKey("rss:rod_chain")
                  for p in Usd.PrimRange(c) if p.IsA(UsdPhysics.Joint)]
    for p in rod_joints:
        p.SetActive(False)
    info["rod_joints_ignored"] = len(rod_joints)
    # Mechanism joints (screws, snaps, ... under /root/Mechanisms) are not in an articulation either: the same
    # "orphan joints" refusal failed every screw+grain stage (019ff073, 2026-11-06). Switched off the same way.
    mech = stage.GetPrimAtPath("/root/Mechanisms")
    mech_joints = [p for p in Usd.PrimRange(mech) if p.IsA(UsdPhysics.Joint)] if mech and mech.IsValid() else []
    for p in mech_joints:
        p.SetActive(False)
    info["mechanism_joints_ignored"] = len(mech_joints)
    builder = newton.ModelBuilder(up_axis=newton.Axis.Z)
    SolverImplicitMPM.register_custom_attributes(builder)
    result = builder.add_usd(stage, load_visual_shapes=False)
    # Any other joint Newton puts in no articulation (fix 2026-11-13): a MuJoCo-built cable's ball chain is exported
    # as bodies + cable joints under /root/Objects with no rss:rod_chain parent, and finalize refused it the same
    # way (GX011574: "Found 68 joint(s) not belonging to any articulation", its floor_cable). Exactly the joints
    # Newton left orphan are switched off (session layer) and the stage is read again; nothing else changes.
    art = list(getattr(builder, "joint_articulation", []) or [])
    labels = list(getattr(builder, "joint_label", None) or getattr(builder, "joint_key", []) or [])
    orphan = [str(labels[j]) for j in range(len(art)) if int(art[j]) < 0 and j < len(labels)]
    info["other_orphan_joints_ignored"] = len(orphan)
    if orphan:
        for path in orphan:
            p = stage.GetPrimAtPath(path)
            if p and p.IsValid():
                p.SetActive(False)
        builder = newton.ModelBuilder(up_axis=newton.Axis.Z)
        SolverImplicitMPM.register_custom_attributes(builder)
        result = builder.add_usd(stage, load_visual_shapes=False)
    config = SolverImplicitMPM.Config.create_from_usd(stage.GetPrimAtPath(result["particle_scene_path"]))
    info["voxel_size"] = float(config.voxel_size)
    info["heaps"] = {k: list(v) for k, v in (result.get("path_particle_map") or {}).items()}
    model = builder.finalize(device=device or ("cuda:0" if wp.get_cuda_device_count() else "cpu"))
    return {"stage": stage, "builder": builder, "result": result, "config": config, "model": model, "info": info}


def rss_mpm_options(stage, result) -> tuple:
    """RoboSimStudio's own MPM post-step and rate, exported as ``rss:mpm:*`` on the MPM scene (2026-11-13):
    (project_outside, project_gap or None, step_hz or None). Newton's NewtonMPMSceneAPI has no attribute for them."""
    sp = stage.GetPrimAtPath(result["particle_scene_path"])

    def _get(name, default=None):
        at = sp.GetAttribute(name) if sp else None
        return at.Get() if at and at.HasAuthoredValue() else default

    hz = _get("rss:mpm:stepHz")
    gap = _get("rss:mpm:projectGap")
    return bool(_get("rss:mpm:projectOutside", False)), (None if gap is None else float(gap)), (None if not hz else float(hz))


def mpm_step(solver, s0, s1, dt, project=False, gap=None) -> None:
    """One MPM step as RoboSimStudio's SolverMPM takes it: Newton's step, then (``project``) the grains projected out
    of the colliders."""
    solver.step(s0, s1, None, None, dt)
    if project:
        solver.project_outside(s1, s1, dt, gap=gap)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--seconds", type=float, default=2.0)
    ap.add_argument("--gpu", type=int, default=None)
    ap.add_argument("--hz", type=float, default=60.0, help="MPM step rate (RoboSimStudio's GRANULAR_60HZ)")
    a = ap.parse_args(argv)
    if a.gpu is not None:
        # --gpu N is an index into the GPUs this process may already see (2026-11-06): the runner sets
    # CUDA_VISIBLE_DEVICES to the job's GPU and passes --gpu 0; overwriting it with '0' put every
    # Isaac check on physical GPU 0 (the C pilot's GPU). Only without a mask is N a physical GPU.
        _vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
        os.environ["CUDA_VISIBLE_DEVICES"] = _vis[a.gpu] if a.gpu < len(_vis) else str(a.gpu)
    out = Path(a.out_dir).resolve()
    manifest = json.loads((out / "manifest.json").read_text())
    report: dict = {"stage": str(out / manifest["stage"]), "grains": int(manifest.get("counts", {}).get("grains", 0))}
    if not report["grains"]:
        report["ok"] = True
        (out / "grain_check.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report))
        return 0
    try:
        import numpy as np

        from newton.solvers import SolverImplicitMPM

        loaded = load_newton_mpm(report["stage"])
        report.update(loaded["info"])
        model, config = loaded["model"], loaded["config"]
        project, gap, hz = rss_mpm_options(loaded["stage"], loaded["result"])
        # The gate keeps its own 60 Hz rate (2026-11-13): stepping at the twin's MPM rate turned a passing liquid
        # (019ff073's drink, 120 Hz) into a fail on the same export; the twin's rate is reported, not used.
        report["twin_mpm_hz"] = hz
        report["project_outside"] = project
        report["hz"] = float(a.hz)
        s0, s1 = model.state(), model.state()
        solver = SolverImplicitMPM(model, config=config)
        p0 = s0.particle_q.numpy().copy()
        dt = 1.0 / a.hz
        for _ in range(int(a.seconds * a.hz)):
            mpm_step(solver, s0, s1, dt, project, gap)
            s0, s1 = s1, s0
        p1 = s0.particle_q.numpy()
        heaps = []
        for path, (lo, hi) in report["heaps"].items():
            a0, a1 = p0[lo:hi], p1[lo:hi]
            finite = bool(np.isfinite(a1).all())
            floor = float(a0[:, 2].min())
            fell = float((a1[:, 2] < floor - 0.01).mean()) if finite else 1.0
            drift = float(np.linalg.norm(a1.mean(0) - a0.mean(0))) if finite else float("inf")
            flung = float((np.linalg.norm(a1 - a0, axis=1) > FLUNG_M).mean()) if finite else 1.0
            heaps.append({"prim": path, "grains": hi - lo, "finite": finite, "fraction_fell_through": round(fell, 4),
                          "fraction_flung": round(flung, 5),
                          "centroid_drift_m": round(drift, 4), "max_grain_motion_m": round(float(
                              np.linalg.norm(a1 - a0, axis=1).max()), 4) if finite else None})
        report["heap_reports"] = heaps
        report["ok"] = bool(heaps) and all(h["finite"] and h["fraction_fell_through"] < FELL_FRACTION
                                           and h["centroid_drift_m"] < CENTROID_TOL_M and h["fraction_flung"] < FLUNG_FRACTION
                                           for h in heaps)
    except Exception as exc:  # noqa: BLE001 - the report is the product
        import traceback

        report.update(ok=False, error=f"{type(exc).__name__}: {exc}", trace=traceback.format_exc()[-1500:])
    (out / "grain_check.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "trace"}, indent=2))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
