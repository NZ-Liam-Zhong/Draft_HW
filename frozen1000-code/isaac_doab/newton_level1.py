"""Newton-MPM Level 1 for granular checks: pose the goal's grain heap, let it settle in Newton, measure fill_fraction.

PhysX (Isaac Level 1) ignores the exported Newton implicit-MPM grains, so a fill_fraction check on them reads the
untouched export. This post-pass runs the grains the way the export's own grain gate does
(rss_isaac_export/grain_check.py ``load_newton_mpm``: Newton ``add_usd`` + ``SolverImplicitMPM``, Isaac's bundled
Newton, no Kit), with:

1. the rigid bodies (containers, mug, pan, tray) at Isaac Level 1's FINAL settled poses (``--body-poses``), else at the
   goal's poses (level1.apply_goal on the stage's session layer), loaded as MPM colliders;
2. the goal's grain positions written into the model's particle_q (velocities zero, solver history reset);
3. ``--seconds`` (default 1 s, at least the checks' hold_s) of SolverImplicitMPM at ``--hz`` (60, RSS GRANULAR_60HZ);
4. every granular fill_fraction check sampled every ``--sample-dt`` by doab_eval's OWN code: the settled points are
   written into the heap's USD points (session layer) and ``doab_eval.Scene.measure`` judges them with the same
   region / containment frames as Isaac, over the last hold_s window (doab_eval.HoldTracker);
5. per posed heap: finite, centroid drift, fraction flung / fallen through (grain_check's own bars).

goal.json ``grain_points``: {heap prim path or task object name: {"file": .npy | "points": [[x,y,z],..],
"frame": "world" | "work_surface", "source": ...}}; n x 3, n = the heap's grain count, in USD points order
(= Newton's path_particle_map order). A count mismatch or bad file is a goal error, never a silent skip.

    <isaac python> newton_level1.py --bundle <isaac dir> --twin <twin> --goal goal.json --out <dir>
                   [--body-poses final_body_poses.json] [--seconds 1.0] [--hz 60] [--sample-dt 0.05] [--gpu N]

Writes <out>/granular.json. level1.py (behind DOAB_NEWTON_GRAIN=1) calls ``run_subprocess`` after its PhysX settle and
``merge_into`` its result: the granular checks' Isaac records are replaced by Newton's (Isaac's kept under "isaac"),
and the verdict also needs the posed heaps to stay put. Limit: one-way coupling -- the bodies are colliders held at
their poses; grains do not push them (Isaac already judged the bodies' own stability).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAIN_CHECK_PATHS = [os.environ.get("DOAB_GRAIN_CHECK", ""),
                     os.path.expanduser("~/rss/rss_real2sim_pipeline/rss_isaac_export/grain_check.py")]
ISAAC_PY = [os.path.expanduser("~/rss/isaac/bin/python.real"), os.path.expanduser("~/rss/isaac/bin/python")]
TIMEOUT_S = 2400


# ------------------------------------------------------------------------------------------- level1 side (no heavy imports)
def wanted(goal: dict | None) -> bool:
    return bool(os.environ.get("DOAB_NEWTON_GRAIN") == "1" and goal and goal.get("grain_points"))


def run_subprocess(bundle, twin, goal: dict, out, body_poses: dict, eval_spec: dict | None = None,
                   seconds: float | None = None) -> dict:
    """From level1 (inside Kit): run this module in Isaac's plain python (its own CUDA context, no Kit), inside the
    caller's Isaac slot (DOAB_SLOT_HELD), and return its granular.json (or an error record)."""
    wd = Path(out) / "newton_l1"
    wd.mkdir(parents=True, exist_ok=True)
    (wd / "body_poses.json").write_text(json.dumps(body_poses))
    (wd / "goal.json").write_text(json.dumps(goal, default=str))  # keeps _dir: grain files resolve as in the original
    py = next((p for p in ISAAC_PY if os.path.exists(p)), sys.executable)
    cmd = [py, str(HERE / "newton_level1.py"), "--bundle", str(bundle), "--goal", str(wd / "goal.json"),
           "--out", str(wd), "--body-poses", str(wd / "body_poses.json")]
    if eval_spec:
        cmd += ["--task", str(eval_spec["task"]), "--info", str(eval_spec["info"])]
    else:
        cmd += ["--twin", str(twin)]
    if seconds:
        cmd += ["--seconds", str(seconds)]
    env = {**os.environ, "DOAB_SLOT_HELD": "1", "PXR_WORK_THREAD_LIMIT": "1"}
    t0 = time.time()
    try:
        with open(wd / "newton_l1.log", "w") as log:
            rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, timeout=TIMEOUT_S).returncode
        g = json.loads((wd / "granular.json").read_text())
    except Exception as exc:  # noqa: BLE001
        tail = (wd / "newton_l1.log").read_text()[-1500:] if (wd / "newton_l1.log").exists() else ""
        g = {"ok": False, "error": f"newton_level1 subprocess: {type(exc).__name__}: {exc}", "log_tail": tail}
        rc = None
    g["subprocess_rc"], g["subprocess_wall_s"] = rc, round(time.time() - t0, 1)
    return g


def merge_into(result: dict, gran: dict | None = None) -> dict:
    """Put Newton's granular check records in place of Isaac's (Isaac's kept under "isaac") and fold the granular
    verdict into result["pass"], with level1's own composition (checks, stable, deformable goal, goal errors)."""
    gran = gran if gran is not None else result.get("granular")
    if gran is None:
        return result
    result["granular"] = gran
    checks = result.get("checks") or []
    idx = list(gran.get("check_indices") or [])
    by_i = {r["i"]: r for r in gran.get("checks") or []}
    for i in idx:
        if i >= len(checks):
            continue
        isaac = checks[i]
        new = by_i.get(i)
        if new is None:  # Newton did not run / measure it: not Isaac's unstepped value either
            new = {"check": isaac.get("check"), "value": None, "pass": None,
                   "unmeasurable": f"newton granular pass: {gran.get('error') or 'no record'}",
                   "detail": {"unmeasurable": f"newton granular pass: {gran.get('error') or 'no record'}"}}
        rec = {k: v for k, v in new.items() if k != "i"}
        rec["check"] = isaac.get("check")
        rec["substrate"] = "newton_mpm_settled"
        rec["isaac"] = {"value": isaac.get("value"), "pass": isaac.get("pass"),
                        "note": "PhysX does not step Newton MPM grains (export / goal-xform positions)"}
        checks[i] = rec
    if idx:
        um = [u for u in result.get("unmeasurable") or [] if u.get("i") not in idx]
        um += [{"i": i, "measure": checks[i]["check"].get("measure"), "args": checks[i]["check"].get("args"),
                "why": checks[i].get("unmeasurable")} for i in idx if i < len(checks) and checks[i].get("pass") is None]
        result["unmeasurable"] = sorted(um, key=lambda u: u["i"])
        result["checks_pass"] = all(r["pass"] is True or (r["pass"] is None and (r.get("detail") or {}).get("history_deferred")
                                                          and not (r.get("detail") or {}).get("unmeasurable"))
                                    for r in checks) if checks else None
    heap_ok = bool(gran.get("heap_ok")) and not gran.get("error")
    result["granular_ok"] = heap_ok
    result["pass"] = bool(result.get("checks_pass")) and bool(result.get("stable")) \
        and bool(result.get("deformable_goal_ok", True)) and heap_ok and not result.get("goal_errors") \
        and not (result.get("goal_applied") or {}).get("errors")
    return result


# ------------------------------------------------------------------------------------------- the Newton pass
def _grain_check():
    import importlib.util

    for p in GRAIN_CHECK_PATHS:
        if p and os.path.exists(p):
            spec = importlib.util.spec_from_file_location("rss_grain_check", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)  # by file: the package __init__ would import the whole exporter
            if hasattr(mod, "load_newton_mpm"):
                mod.__path_used__ = p
                return mod
    raise RuntimeError("no grain_check.py with load_newton_mpm (the loader refactor) at " + ", ".join(filter(None, GRAIN_CHECK_PATHS)))


def _load_points(spec: dict, goal: dict, surface):
    import numpy as np

    if "points" in spec:
        W = np.asarray(spec["points"], float)
    else:
        f = Path(spec["file"])
        if not f.is_absolute():
            f = Path(goal.get("_dir") or ".") / f
        W = np.load(str(f)).astype(float)
    W = W.reshape(-1, 3)
    fr = spec.get("frame", "world")
    if fr == "work_surface":
        W = W + np.asarray(surface, float)
    elif fr != "world":
        raise ValueError(f"frame {fr!r} (world | work_surface)")
    if not np.isfinite(W).all():
        raise ValueError("non-finite goal grain points")
    return W


def _set_usd_points(stage, prim_path, W):
    """World points -> the Points prim's local points (session layer), deform_points' convention."""
    import numpy as np
    from pxr import UsdGeom, Vt

    from doab_eval import gf_to_np

    prim = stage.GetPrimAtPath(prim_path)
    m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
    L = (np.asarray(W, float) - m[:3, 3]) @ np.linalg.inv(m[:3, :3].T)
    prim.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(L, dtype=np.float32)))


def _authored_schemas(prim) -> list:
    md = prim.GetMetadata("apiSchemas")
    if md is None:
        return []
    try:
        return [str(x) for x in md.ApplyOperations([])]
    except Exception:  # noqa: BLE001
        return [str(x) for x in list(md.prependedItems) + list(md.appendedItems) + list(md.explicitItems)]


def _granular_adapter(sc, stage) -> list:
    """doab_eval.Scene's own granular rule (a Points prim with points and PhysicsDeformableBodyAPI / a Newton* API
    schema), applied to the AUTHORED apiSchemas list: outside Kit, pxr has no Newton / PhysicsDeformableBody schema
    plugins and GetAppliedSchemas() drops those names, so Scene finds no grains in plain Isaac python."""
    added = []
    for p in stage.Traverse():
        path = str(p.GetPath())
        if path in sc.deformables or p.GetTypeName() != "Points" or not p.GetAttribute("points"):
            continue
        if any(a == "PhysicsDeformableBodyAPI" or a.startswith("Newton") for a in _authored_schemas(p)):
            sc.deformables[path] = path
            sc.granular.add(path)
            added.append(path)
    return added


def run(bundle: Path, twin: Path | None, goal: dict, out: Path, body_poses: dict | None = None,
        seconds: float = 1.0, hz: float = 60.0, sample_dt: float = 0.05, eval_spec: dict | None = None) -> dict:
    os.environ.setdefault("PXR_WORK_THREAD_LIMIT", "1")
    sys.path.insert(0, str(HERE))
    import numpy as np

    rep: dict = {"bundle": str(bundle), "twin": str(twin), "hz": hz, "sample_dt": sample_dt,
                 "body_poses_from": "isaac_level1_final" if body_poses else "goal"}
    t_wall = time.time()
    try:
        from pxr import Usd

        import doab_eval as de
        import level1 as l1

        gc = _grain_check()
        rep["grain_check"] = gc.__path_used__
        if eval_spec:
            manifest, checks, info = de.eval_package(bundle, eval_spec["task"], eval_spec["info"])
            twin = bundle
        else:
            manifest = json.loads((bundle / "manifest.json").read_text())
            checks = (json.loads((twin / "task.json").read_text()).get("success") or {}).get("checks") or []
            info = de.load_twin_info(twin, bundle=bundle)
        stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
        stage.SetEditTarget(stage.GetSessionLayer())
        sc = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)  # USD poses only
        rep["granular_by_authored_schema"] = _granular_adapter(sc, stage)
        # the granular fill_fraction checks
        idx = []
        for i, c in enumerate(checks):
            a = (c.get("args") or {}).get("a")
            if c.get("measure") == "fill_fraction" and isinstance(a, str) and sc._deformable_or_none(a) in sc.granular:
                idx.append(i)
        rep["check_indices"] = idx
        if not idx:
            rep.update(ok=True, heap_ok=True, skipped="no fill_fraction check on a granular (Newton MPM) body")
            return rep
        # rigid bodies: Isaac's final poses, else the goal's (level1.apply_goal), all in the session layer
        g_rest = {k: v for k, v in goal.items() if k != "grain_points"}
        if body_poses:
            for path in sorted(body_poses):  # parents before children (set_world_pose keeps the parent's frame)
                v = body_poses[path]
                if stage.GetPrimAtPath(path):
                    l1.set_world_pose(stage, path, v[:3], v[3:7])
            rep["bodies_posed"] = len(body_poses)
        else:
            applied = l1.apply_goal(stage, manifest, g_rest, sc)
            rep["goal_applied_errors"] = applied.get("errors")
        # the goal's grain points, per heap
        posed = {}
        for key, spec in (goal.get("grain_points") or {}).items():
            prim = key if key in sc.granular else sc._deformable_or_none(key)
            if prim not in sc.granular:
                raise ValueError(f"grain_points {key!r}: not a granular (Newton MPM) body")
            posed[prim] = _load_points(spec, goal, sc.surface)
        # Newton, loaded exactly as the grain gate loads it (the posed stage, session layer included)
        loaded = gc.load_newton_mpm(stage)
        rep.update({k: v for k, v in loaded["info"].items() if k != "heaps"})
        heaps = {k: tuple(v) for k, v in loaded["info"]["heaps"].items()}
        model, config, res = loaded["model"], loaded["config"], loaded["result"]
        import warp as wp
        from newton.solvers import SolverImplicitMPM

        q = model.particle_q.numpy().copy()
        # order check: Newton's range for a heap == that prim's USD world points, in order (so goal files in USD
        # points order land on the right grains). Before any grain pose is written.
        order = {}
        for prim, (lo, hi) in heaps.items():
            if prim in sc.granular:
                ref = sc.deform_points(prim)
                order[prim] = round(float(np.abs(q[lo:hi] - ref).max()), 6) if len(ref) == hi - lo else f"count {len(ref)} vs {hi - lo}"
        rep["order_check_max_abs_m"] = order
        bad = {p: v for p, v in order.items() if not isinstance(v, float) or v > 1e-4}
        if bad:
            raise RuntimeError(f"Newton particle order / pose differs from USD points: {bad}")
        for prim, W in posed.items():
            if prim not in heaps:
                raise ValueError(f"{prim}: not in Newton's particle map")
            lo, hi = heaps[prim]
            if len(W) != hi - lo:
                raise ValueError(f"grain_points {prim}: {len(W)} points, the heap has {hi - lo}")
            q[lo:hi] = W
        model.particle_q.assign(q.astype(np.float32))
        if model.particle_qd is not None:
            model.particle_qd.zero_()
        # rigid poses as Newton holds them vs as asked (Isaac final / goal): a loader / pose mismatch shows here
        bq0 = model.body_q.numpy().copy() if model.body_count else np.zeros((0, 7))
        pbm = res.get("path_body_map") or {}
        perr = []
        for path, b in pbm.items():
            if body_poses and path in body_poses:
                perr.append(float(np.linalg.norm(bq0[b][:3] - np.asarray(body_poses[path][:3], float))))
        rep["body_pose_vs_requested_max_m"] = round(max(perr), 6) if perr else None
        rep["n_bodies_newton"] = int(model.body_count)
        s0, s1 = model.state(), model.state()
        solver = SolverImplicitMPM(model, config=config)
        solver.reset(s0)
        # the twin's MPM rate and RSS's post-step projection, read as the grain gate reads them (when it can)
        if hasattr(gc, "rss_mpm_options") and hasattr(gc, "mpm_step"):
            project, gap, hz_scene = gc.rss_mpm_options(stage, res)
            # stepped at --hz (60), like the grain gate: the twin's own rate is reported, not used (fixer 1,
            # 2026-11-13: 019ff073's resting drink failed when stepped at its twin's 120 Hz)
            rep["twin_mpm_hz"] = hz_scene
            rep["projection"] = {"project_outside": bool(project), "gap": gap, "source": "grain_check.rss_mpm_options"}

            def step(a_, b_, dt_):
                gc.mpm_step(solver, a_, b_, dt_, project, gap)
        else:
            rep["projection"] = "unavailable (grain_check has no rss_mpm_options / mpm_step): plain solver.step"

            def step(a_, b_, dt_):
                solver.step(a_, b_, None, None, dt_)
        rep["hz"] = hz
        n_steps = int(math.ceil(seconds * hz))
        every = max(1, int(round(sample_dt * hz)))
        sub = [checks[i] for i in idx]
        tracker = de.HoldTracker(sub)
        meas_prims = sorted({sc._deformable_or_none((c.get("args") or {}).get("a")) for c in sub})
        p_start = s0.particle_q.numpy().copy()
        dt, t = 1.0 / hz, 0.0
        t_sim = time.time()
        t0_vals = None
        for k in range(n_steps + 1):
            if k:
                step(s0, s1, dt)
                s0, s1 = s1, s0
                t += dt
            if k % every == 0 or k == n_steps:
                P = s0.particle_q.numpy()
                for prim in meas_prims:
                    lo, hi = heaps[prim]
                    _set_usd_points(stage, prim, P[lo:hi])
                got = sc.measure_all(sub)
                tracker.add(t, got)
                if t0_vals is None:
                    t0_vals = [r.get("value") for r in got]
        wp.synchronize()
        rep["sim_wall_s"] = round(time.time() - t_sim, 1)
        rep["seconds"], rep["steps"] = round(t, 4), n_steps
        recs = tracker.verdict()
        for i, r, v0 in zip(idx, recs, t0_vals or [None] * len(idx)):
            r["i"] = i
            r["value_at_pose"] = v0
        rep["checks"] = recs
        # the posed heaps must rest where they were put (grain_check's own bars)
        P = s0.particle_q.numpy()
        hrep = []
        for prim, (lo, hi) in heaps.items():
            a0, a1 = p_start[lo:hi], P[lo:hi]
            fin = bool(np.isfinite(a1).all())
            mv = np.linalg.norm(a1 - a0, axis=1) if fin else None
            # "fell through" = ended > 1 cm below the lowest material under the heap at the start: its own lowest
            # grain, or another heap's grains inside its footprint (GX011574's pins posed ON the bowl's existing
            # pins sink with that layer; that is not falling through a surface)
            ref_z = float(a0[:, 2].min())
            if prim in posed:
                flo, fhi = a0[:, :2].min(0), a0[:, :2].max(0)
                under = np.all((p_start[:, :2] >= flo) & (p_start[:, :2] <= fhi), axis=1)
                under[lo:hi] = False
                if under.any():
                    ref_z = min(ref_z, float(p_start[under, 2].min()))
            h = {"prim": prim, "grains": hi - lo, "posed": prim in posed, "finite": fin,
                 "centroid_drift_m": round(float(np.linalg.norm(a1.mean(0) - a0.mean(0))), 5) if fin else None,
                 "fraction_flung": round(float((mv > gc.FLUNG_M).mean()), 5) if fin else 1.0,
                 "fraction_fell_through": round(float((a1[:, 2] < ref_z - 0.01).mean()), 5) if fin else 1.0,
                 "fell_reference_z": round(ref_z, 5),
                 "p95_grain_motion_m": round(float(np.quantile(mv, 0.95)), 5) if fin else None}
            h["ok"] = fin and (not h["posed"] or (h["centroid_drift_m"] < gc.CENTROID_TOL_M
                                                  and h["fraction_flung"] < gc.FLUNG_FRACTION
                                                  and h["fraction_fell_through"] < gc.FELL_FRACTION))
            hrep.append(h)
            if prim in posed:
                np.save(str(Path(out) / f"settled_{prim.rsplit('/', 1)[-1]}.npy"), a1.astype(np.float32))
        rep["heaps"] = hrep
        # heaps the goal did not pose are judged by the export's grain gate, not here: listed when they move
        rep["unposed_heaps_over_grain_check_bars"] = [
            h["prim"] for h in hrep if not h["posed"] and h["finite"] and not (
                h["centroid_drift_m"] < gc.CENTROID_TOL_M and h["fraction_flung"] < gc.FLUNG_FRACTION
                and h["fraction_fell_through"] < gc.FELL_FRACTION)]
        bq1 = s0.body_q.numpy() if model.body_count else bq0
        rep["body_motion_max_m"] = round(float(np.abs(bq1[:, :3] - bq0[:, :3]).max()), 6) if model.body_count else 0.0
        rep["bars"] = {"centroid_drift_m": gc.CENTROID_TOL_M, "fraction_flung": gc.FLUNG_FRACTION, "flung_m": gc.FLUNG_M,
                       "fraction_fell_through": gc.FELL_FRACTION}
        rep["posed_heaps"] = {p: int(len(W)) for p, W in posed.items()}
        rep["heap_ok"] = all(h["ok"] for h in hrep)
        rep["checks_pass"] = all(r["pass"] is True for r in recs)
        rep["ok"] = rep["heap_ok"] and rep["checks_pass"]
    except Exception as exc:  # noqa: BLE001 - the report is the product
        import traceback

        rep.update(ok=False, heap_ok=False, error=f"{type(exc).__name__}: {exc}", trace=traceback.format_exc()[-2500:])
    rep["wall_s"] = round(time.time() - t_wall, 1)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--twin")
    ap.add_argument("--task")
    ap.add_argument("--info")
    ap.add_argument("--goal", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--body-poses", help="{body prim: [x,y,z,qx,qy,qz,qw]} (Isaac Level 1's final poses)")
    ap.add_argument("--seconds", type=float, default=1.0)
    ap.add_argument("--hz", type=float, default=60.0)
    ap.add_argument("--sample-dt", type=float, default=0.05)
    ap.add_argument("--gpu", type=int, default=None)
    a = ap.parse_args(argv)
    if a.gpu is not None:  # grain_check's convention: an index into the GPUs this process may see
        vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
        os.environ["CUDA_VISIBLE_DEVICES"] = vis[a.gpu] if a.gpu < len(vis) else str(a.gpu)
    goal = json.loads(Path(a.goal).read_text())
    goal.setdefault("_dir", str(Path(a.goal).resolve().parent))
    ev = {"task": Path(a.task).resolve(), "info": Path(a.info).resolve()} if a.task else None
    if not ev and not a.twin:
        ap.error("--twin, or --task and --info")
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bp = json.loads(Path(a.body_poses).read_text()) if a.body_poses else None
    holds = []
    try:
        if not ev:
            holds = [float(c.get("hold_s") or 0) for c in
                     (json.loads((Path(a.twin) / "task.json").read_text()).get("success") or {}).get("checks") or []
                     if c.get("measure") == "fill_fraction"]
    except Exception:  # noqa: BLE001
        pass
    secs = max([a.seconds] + holds)
    rep = run(Path(a.bundle).resolve(), Path(a.twin).resolve() if a.twin else None, goal, out, bp, secs, a.hz,
              a.sample_dt, ev)
    (out / "granular.json").write_text(json.dumps(rep, indent=2, default=str))
    print("NEWTON_L1 " + json.dumps({k: rep.get(k) for k in ("ok", "heap_ok", "checks_pass", "error", "wall_s", "sim_wall_s")}
                                    | {"checks": [(r["i"], r.get("value_at_pose"), r.get("value"), r.get("pass"))
                                                  for r in rep.get("checks") or []]}, default=str), flush=True)
    return 0 if rep.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
