"""Level 1 goal-state doability: put the scene in its goal state, let go, and see whether the task's checks hold.

    <isaac python> level1.py --bundle <isaac dir> --twin <twin dir> --goal goal.json --out <dir>
                             [--seconds 2.0] [--sample-dt 0.05] [--snapshot] [--gpu N]

goal.json: {"poses": {object: [x,y,z,qx,qy,qz,qw] or [x,y,z] (keeps orientation)},
"joints": {joint prim path | manifest joints key | unique short name: value}, "mechanisms": {name: state}}
(world poses; joint values in rad / m; a joined mechanism state with no pose for its moving part puts that part
at its mated pose). The stage is opened, the goal written into USD (zero velocities, goal-state joints enabled and
the others disabled; buttons/latches start in the goal state), attached to PhysX and stepped >= --seconds with
nothing holding anything. Every check (task.json success.checks, doab_eval definitions) is sampled every
--sample-dt and judged over its last hold_s window. Also: nothing non-finite, no body moves > 20 mm after the
first 0.5 s. With --snapshot, one PNG from the ego camera (else the first camera). Writes <out>/level1_result.json.

GRADER v3 (rubric v3, 2026-11-21) -- OPT-IN: a task.json with none of these keys runs and reports exactly as before.
* task "settle_s": S -- the generic settle: motion is measured from S (not 0.5 s) and the run lasts at least
  S + max(POST_SETTLE_S, every check's hold_s), so every hold window lies after the settle (v3 tasks: 4.0).
* task "detail_checks": [...] -- measured and judged like success.checks (same hold windows), reported as
  result["detail_checks"] and result["detail_score"] {passed, total, unmeasurable, score}; never part of pass.
* task "level2_checks_v3": [...] -- not measured by Level 1: result["level2_checks_v3"] {n, status: pending}.
* --negative-control (no --goal): the START state (nothing applied), same settle and hold windows; writes
  <out>/negative_control.json with result["negative_control"]: which CORE checks already pass, each one's fail
  margin vs the rubric's clear margin (> 25% of the threshold, or > 2 cm for metre measures); pass = no CORE check
  passes at the start.
* --settle-out DIR (goal_settle.py): apply the goal, simulate --seconds, write the RESTED state as a goal file
  DIR/goal.json in the same format (poses from the final PhysX poses, joint values re-measured, deformables' points
  as DIR/<name>_goal_points.npy), DIR/goal_settle_report.json, and <out>/goal_settle_result.json (whether the CORE
  checks hold on the rested state = the checks of this run).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

SETTLE_S = 0.5
MOVE_TOL_M = 0.02
ROPE_MOVE_TOL_M = 0.05
DEFORM_DRIFT_TOL_M = 0.02  # a goal-shaped deformable: 95th-percentile vertex drift after the settle (cloth tolerance)
# grader v3 (opt-in task keys; absent = behaviour unchanged)
V3_TASK_KEYS = ("settle_s", "detail_checks", "level2_checks_v3")
POST_SETTLE_S = 1.5  # with task settle_s: the run lasts at least settle_s + this (the default run's 2.0 - 0.5)
NEGCTL_REL = 0.25  # rubric v3 #5: a CORE change-clause fails at the start by > 25% of its threshold...
NEGCTL_ABS_M = 0.02  # ...or by > 2 cm (metre measures)
METRE_MEASURES = {"distance", "height", "apart", "side_of", "hands_clear"}
RESULT_FILES = {"level1": "level1_result.json", "negative_control": "negative_control.json",
                "goal_settle": "goal_settle_result.json"}


def v3_options(task: dict) -> dict:
    """the task's grader v3 opt-in keys ({} for a task without any: every default path unchanged)"""
    opts = {k: task[k] for k in V3_TASK_KEYS if k in task}
    if "settle_s" in opts:
        s = opts["settle_s"]
        if isinstance(s, bool) or not isinstance(s, (int, float)) or not 0.0 < float(s) <= 30.0:
            raise ValueError(f"task settle_s {s!r}: a number of seconds in (0, 30]")
    for k in ("detail_checks", "level2_checks_v3"):
        if k in opts and not (isinstance(opts[k], list) and all(isinstance(c, dict) for c in opts[k])):
            raise ValueError(f"task {k}: a list of checks")
    return opts


def negative_control_report(rec) -> dict:
    """rubric v3 #5 on the start state: which CORE checks already pass, and whether each failing one fails by a clear
    margin (> NEGCTL_REL of its threshold, or > NEGCTL_ABS_M for a metre measure)"""
    rows = []
    for i, r in enumerate(rec):
        c = r["check"]
        v, tgt, op = r.get("value"), c.get("value"), c.get("op")
        margin = clear = None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(tgt, (int, float)) \
                and not isinstance(tgt, bool) and op in (">=", ">", "<=", "<"):
            margin = round(float(tgt - v) if op in (">=", ">") else float(v - tgt), 6)  # > 0: fails by this much
            clear = bool(margin > NEGCTL_REL * abs(float(tgt)) or (c.get("measure") in METRE_MEASURES
                                                                   and margin > NEGCTL_ABS_M))
        a = (c.get("args") or {}).get("a")
        rows.append({"i": i, "measure": c.get("measure"), "a": a if isinstance(a, str) else None,
                     "b": (c.get("args") or {}).get("b") if isinstance((c.get("args") or {}).get("b"), str) else None,
                     "op": op, "target": tgt, "value": v, "pass_at_start": r.get("pass"), "fail_margin": margin,
                     "clear_margin": clear})
    passing = [x["i"] for x in rows if x["pass_at_start"] is True]
    unjudged = [x["i"] for x in rows if x["pass_at_start"] is None]
    near = [x["i"] for x in rows if x["pass_at_start"] is False and x["clear_margin"] is False]
    conj = all(r.get("pass") is True for r in rec) if rec else None
    return {"checks": rows, "core_already_passing": passing, "core_unjudged": unjudged,
            "core_failing_without_clear_margin": near, "core_conjunction_passes_at_start": conj,
            "ok": bool(rec) and not passing and conj is False,
            "note": "ok = no CORE check passes on the start state after the settle; a passing check is allowed only "
                    "as a qualifier tied to a failing change-check on the same object (rubric #5): judged by a person"}


def start_app(gpu=None):
    config = {"headless": True}
    if gpu is not None:
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
    from isaacsim import SimulationApp

    return SimulationApp(config)


def open_stage(path: Path, use_context: bool):
    if use_context:
        import omni.usd

        ctx = omni.usd.get_context()
        ctx.open_stage(str(path))
        return ctx.get_stage()
    from pxr import Usd

    return Usd.Stage.Open(str(path))


def set_world_pose(stage, path, p, q, zero_velocity=True):
    """Author a prim's world pose (xyz, xyzw) as its local translate/orient, keeping its scale."""
    from pxr import Gf, UsdGeom

    prim = stage.GetPrimAtPath(path)
    xf = UsdGeom.Xformable(prim)
    parent = UsdGeom.Xformable(prim.GetParent()).ComputeLocalToWorldTransform(0) if prim.GetParent() else Gf.Matrix4d(1)
    world = Gf.Matrix4d().SetRotate(Gf.Quatd(float(q[3]), Gf.Vec3d(*map(float, q[:3])))) * Gf.Matrix4d().SetTranslate(
        Gf.Vec3d(*map(float, p)))
    local = world * parent.GetInverse()
    t = local.ExtractTranslation()
    r = local.RemoveScaleShear().ExtractRotationQuat()
    ops = {op.GetOpType(): op for op in xf.GetOrderedXformOps()}
    T, O = UsdGeom.XformOp.TypeTranslate, UsdGeom.XformOp.TypeOrient
    if T not in ops or O not in ops:
        scale = ops.get(UsdGeom.XformOp.TypeScale)
        sval = scale.Get() if scale else None
        xf.ClearXformOpOrder()

        def _authored_precision(name, default):
            # keep the precision of an op attribute the asset already authors (quatd orient, double3 scale, ...)
            a = prim.GetAttribute(name)
            tn = str(a.GetTypeName()) if a and a.GetTypeName() else ""
            if tn.endswith("d"):
                return UsdGeom.XformOp.PrecisionDouble
            if tn.endswith("f"):
                return UsdGeom.XformOp.PrecisionFloat
            if tn.endswith("h"):
                return UsdGeom.XformOp.PrecisionHalf
            return default

        ops = {T: xf.AddTranslateOp(_authored_precision("xformOp:translate", UsdGeom.XformOp.PrecisionDouble)),
               O: xf.AddOrientOp(_authored_precision("xformOp:orient", UsdGeom.XformOp.PrecisionFloat))}
        if sval is not None:
            xf.AddScaleOp(_authored_precision("xformOp:scale", UsdGeom.XformOp.PrecisionFloat)).Set(sval)
    tt = ops[T].GetAttr().GetTypeName().type.typeName
    ops[T].Set(Gf.Vec3d(*t) if "3d" in tt else Gf.Vec3f(*t))
    ot = ops[O].GetAttr().GetTypeName().type.typeName
    ops[O].Set(Gf.Quatd(r) if "Quatd" in ot else Gf.Quatf(float(r.GetReal()), Gf.Vec3f(*r.GetImaginary())))
    if zero_velocity:
        for name in ("physics:velocity", "physics:angularVelocity"):
            a = prim.GetAttribute(name)
            if a:
                a.Set(Gf.Vec3f(0, 0, 0))


TET_VOL_RATIO_OK = (0.8, 1.25)  # median tet volume, end / written goal shape: outside it the goal shape collapsed


def _written_shape_report(scene, pts_prim, Wg):
    """A goal-shaped deformable at the end vs the shape level1 WROTE: rigid-aligned (Kabsch) vertex error, and for a
    volume deformable (a TetMesh: tetVertexIndices) the per-tet volume ratio end / written. collapsed = median tet
    volume ratio outside TET_VOL_RATIO_OK (a uniformly shrunk or blown-up copy keeps a small rigid-aligned drift)."""
    import numpy as np

    P = scene.deform_points(pts_prim)
    out = {}
    if len(P) != len(Wg):
        return {"error": f"count {len(P)} vs written {len(Wg)}"}
    R, t = _kabsch(Wg, P)
    e = np.linalg.norm(Wg @ R.T + t - P, axis=1)
    out["aligned_err_median_m"] = round(float(np.median(e)), 5)
    out["aligned_err_p95_m"] = round(float(np.quantile(e, 0.95)), 5)
    prim = scene.stage.GetPrimAtPath(pts_prim)
    a = prim.GetAttribute("tetVertexIndices")
    tets = a.Get() if a else None
    if tets is not None and len(tets):
        T = np.asarray(tets, int).reshape(-1, 4)

        def vol(X):
            return np.einsum("ij,ij->i", np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]),
                             X[T[:, 3]] - X[T[:, 0]]) / 6.0
        v0, v1 = vol(Wg), vol(P)
        ok = np.abs(v0) > 1e-15
        if ok.any():
            r = v1[ok] / v0[ok]
            med = float(np.median(r))
            out["tet_volume_ratio_median"] = round(med, 4)
            out["tet_volume_ratio_p5_p95"] = [round(float(np.quantile(r, 0.05)), 4), round(float(np.quantile(r, 0.95)), 4)]
            out["collapsed"] = not (TET_VOL_RATIO_OK[0] <= med <= TET_VOL_RATIO_OK[1])
    return out


def _own_layer_nearest(P, x, k=8, pool=40):
    """indices of the k points of P nearest x on x's OWN film layer: among the pool nearest, split along their
    thinnest direction (the two layers of a flat bag) at the widest gap, and keep the side nearer x (GX011136: a
    strip fitted to 4 points of each layer landed half the layer gap off when the goal opened the mouth)"""
    import numpy as np

    d = np.linalg.norm(P - x, axis=1)
    cand = np.argsort(d)[:pool]
    Q = P[cand]
    _, _, vt = np.linalg.svd(Q - Q.mean(axis=0), full_matrices=False)
    s = (Q - x) @ vt[2]
    order = np.argsort(s)
    gaps = np.diff(s[order])
    if len(gaps) and gaps.max() > 3.0 * (np.median(gaps) + 1e-9) and gaps.max() > 1e-3:
        cut = int(np.argmax(gaps)) + 1
        lo, hi = order[:cut], order[cut:]
        side = lo if abs(s[lo].mean()) <= abs(s[hi].mean()) else hi
        cand = cand[side]
    return cand[np.argsort(d[cand])[:k]]


VOLUME_SIM_API = "OmniPhysicsVolumeDeformableSimAPI"
POSE_API = "OmniPhysicsDeformablePoseAPI"


def volume_bind_pose(stage, paths=None) -> dict:
    """Give each volume deformable (UsdGeom.TetMesh with OmniPhysicsVolumeDeformableSimAPI) a bind pose equal to its
    rest shape (OmniPhysicsDeformablePoseAPI, purposes ["bindPose"], points = omniphysics:restShapePoints), unless it
    already has one. Isaac 6.2 / omni.physx 110.4 embeds the rest shape in the bind pose; with none it uses the mesh's
    current points, i.e. the START shape, and rescales the rest shape uniformly by maxextent(points) / maxextent(rest)
    (fixer 7d repro, 2026-11-14: a folded wrist weight came back as its flat rest x0.549, J 0.16; a 0.8-scaled start
    kept 0.8 as its rest). With the bind pose = rest, the body keeps its own rest shape, size and mass and starts in
    the written shape. Rest shape, material and topology are not changed. Idempotent; paths=None: every volume body."""
    import numpy as np
    from pxr import Sdf

    done, skipped, unbound = [], {}, {}
    prims = [stage.GetPrimAtPath(p) for p in paths] if paths is not None else list(stage.Traverse())
    for prim in prims:
        if not prim or not prim.IsValid() or VOLUME_SIM_API not in [str(s) for s in prim.GetAppliedSchemas()]:
            continue
        rest = prim.GetAttribute("omniphysics:restShapePoints")
        rest = rest.Get() if rest else None
        pts = prim.GetAttribute("points").Get() if prim.GetAttribute("points") else None
        if rest is None or pts is None or len(rest) != len(pts):
            skipped[str(prim.GetPath())] = "no rest shape with the points' count"
            continue
        names = [str(s)[len(POSE_API) + 1:] for s in prim.GetAppliedSchemas() if str(s).startswith(POSE_API + ":")]
        if any("bindPose" in (prim.GetAttribute(f"deformablePose:{n}:omniphysics:purposes").Get() or []) for n in names):
            continue
        # a graphics mesh under the body would need its own bind pose (the schema's rule): not ours to guess
        body = prim if "OmniPhysicsDeformableBodyAPI" in [str(s) for s in prim.GetAppliedSchemas()] else prim.GetParent()
        others = [c for c in Usd_children(stage, str(body.GetPath())) if c != str(prim.GetPath())
                  and stage.GetPrimAtPath(c).GetAttribute("points")]
        if others:
            skipped[str(prim.GetPath())] = f"other point-based meshes under the body: {others[:3]}"
            r_, q_ = np.asarray(rest, float), np.asarray(pts, float)
            sc_ = float((q_.max(0) - q_.min(0)).max() / max((r_.max(0) - r_.min(0)).max(), 1e-12))
            if abs(sc_ - 1.0) > 1e-3:
                unbound[str(prim.GetPath())] = round(sc_, 4)
            continue
        inst = "default" if "default" not in names else "rssbind"
        prim.AddAppliedSchema(f"{POSE_API}:{inst}")
        prim.CreateAttribute(f"deformablePose:{inst}:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(rest)
        prim.CreateAttribute(f"deformablePose:{inst}:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(["bindPose"])
        r, q = np.asarray(rest, float), np.asarray(pts, float)
        done.append({"prim": str(prim.GetPath()), "parse_scale_avoided": round(
            float((q.max(0) - q.min(0)).max() / max((r.max(0) - r.min(0)).max(), 1e-12)), 4)})
    return {"bound": done, "skipped": skipped, "unbound_rescaled": unbound}


def apply_deformable_points(stage, goal: dict, sc, log: dict) -> list:
    """goal["deformable_points"] {name: {file | points, frame: world | work_surface, n}}: a deformable's goal SHAPE --
    its simulation mesh's vertices in USD points order (user decision 2026-11-13: bags packed round their contents,
    a folded sleeve). Written as local points of the sim mesh (and of a separate visual mesh with the same count),
    velocities zeroed. A count mismatch or a bad file is a goal error (no verdict), never a silent skip."""
    import numpy as np
    from pxr import UsdGeom, Vt, Gf

    from doab_eval import gf_to_np

    shaped = []
    for name, spec in (goal.get("deformable_points") or {}).items():
        try:
            pts_prim = sc.deformable_of(name)
            if pts_prim is None:
                raise ValueError(f"{name!r} is not a deformable")
            if "points" in spec:
                W = np.asarray(spec["points"], float)
            else:
                f = Path(spec["file"])
                if not f.is_absolute():
                    f = Path(goal.get("_dir") or ".") / f
                W = np.load(str(f)).astype(float)
            W = W.reshape(-1, 3)
            if spec.get("frame", "world") == "work_surface":
                W = W + sc.surface
            elif spec.get("frame", "world") != "world":
                raise ValueError(f"frame {spec.get('frame')!r} (world | work_surface)")
            start_w = sc.deform_points(pts_prim)  # its start shape (world), before the goal shape is written
            targets = [pts_prim]
            body = next((b for b, p in sc.deformables.items() if p == pts_prim), pts_prim)
            for c in Usd_children(stage, body):
                if c != pts_prim and stage.GetPrimAtPath(c).GetAttribute("points") and \
                        len(stage.GetPrimAtPath(c).GetAttribute("points").Get() or []) == len(W):
                    targets.append(c)  # a separate visual / surface mesh with the same vertices
            done = []
            for tp in targets:
                prim = stage.GetPrimAtPath(tp)
                cur = prim.GetAttribute("points").Get()
                if cur is None or len(cur) != len(W):
                    if tp == pts_prim:
                        raise ValueError(f"point count mismatch: goal {len(W)} vs {tp} {0 if cur is None else len(cur)}")
                    continue
                m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
                # deform_points' convention: world = local @ m[:3,:3].T + m[:3,3]  ->  local = (world - t) @ inv(R^T)
                L = (W - m[:3, 3]) @ np.linalg.inv(m[:3, :3].T)
                prim.GetAttribute("points").Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, v)) for v in L]))
                for vel in ("velocities", "physxDeformable:simulationVelocities"):
                    a = prim.GetAttribute(vel)
                    if a and a.Get() is not None and len(a.Get()) == len(W):
                        a.Set(Vt.Vec3fArray([Gf.Vec3f(0, 0, 0)] * len(W)))
                done.append(tp)
            vb = volume_bind_pose(stage, [pts_prim])  # a volume body: keep its rest (no rescale to the written shape)
            # its seal / stick strips ride its lips (attachments): move each with the best-fit rigid motion of the lip
            # vertices nearest it, start -> goal (left behind, they drag the lips back: d6784057 a1, 0.3 m)
            body_path = next((b for b, p in sc.deformables.items() if p == pts_prim), pts_prim)
            strips_moved = []
            for d in sc.mech.values():
                prm = d.get("params") or {}
                bag = prm.get("bag") or (prm.get("soft") or {}).get("path") or prm.get("sheet")
                if d.get("type") in ("seal", "stick") and bag and (bag == body_path or pts_prim.startswith(bag)):
                    scope = "/root/Mechanisms/" + str(d.get("name")) + "/"
                    for b in [r for r in sc.rigid if r.startswith(scope)]:
                        if b in (getattr(sc, "_goal_posed", None) or ()):
                            continue  # the goal gives this strip's pose explicitly: kept (GX011136, fixer 1aa)
                        bp, bq = sc.usd_pose(b)
                        idx = _own_layer_nearest(start_w, bp, 8)
                        R, t = _kabsch(start_w[idx], W[idx])
                        set_world_pose(stage, b, R @ bp + t, _quat_mul_R(R, bq))
                        strips_moved.append(b)
            shaped.append(name)
            if not hasattr(sc, "goal_shape_written"):
                sc.goal_shape_written = {}
            sc.goal_shape_written[name] = W.copy()  # the WRITTEN goal shape (world): the settle must keep it
            log.setdefault("deformable_points", {})[name] = {"prims": done, "n": int(len(W)), "strips_moved": len(strips_moved),
                                                            "volume_bind_pose": vb["bound"] or None,
                                                            "source": spec.get("source"), "frame": spec.get("frame", "world")}
        except Exception as exc:  # noqa: BLE001
            log.setdefault("errors", []).append(f"deformable_points {name}: {type(exc).__name__}: {exc}")
    return shaped


def _joint_frames(stage, jpath):
    """(body0, (p0, q0 xyzw), body1, (p1, q1 xyzw)) of a USD physics joint."""
    import numpy as np
    from pxr import UsdPhysics

    j = UsdPhysics.Joint(stage.GetPrimAtPath(jpath))
    b0, b1 = j.GetBody0Rel().GetTargets(), j.GetBody1Rel().GetTargets()

    def fr(pos, rot):
        p = np.array(list(pos.Get() or (0, 0, 0)), float)
        r = rot.Get()
        q = np.array([*r.GetImaginary(), r.GetReal()], float) if r is not None else np.array([0, 0, 0, 1.0])
        return p, q
    return (str(b0[0]) if b0 else None, fr(j.GetLocalPos0Attr(), j.GetLocalRot0Attr()),
            str(b1[0]) if b1 else None, fr(j.GetLocalPos1Attr(), j.GetLocalRot1Attr()))


def reframe_threaded_turns(stage, goal, sc, log):
    """A screw whose goal state is "threaded": its turn joint's carrier-side frame (localPos0/Rot0) is pointed at the
    screw's pose NOW, as mech_runtime._reframe_thread does before re-enabling the thread -- the exported frame comes
    from the build pose, and enabling it as is yanks the screw there (019fe5ee: a screw built loose exploded)."""
    from pxr import Gf, UsdPhysics

    from doab_eval import pose_inv, pose_mul

    for name, state in (goal.get("mechanisms") or {}).items():
        d = sc.mech.get(name)
        if not d or d.get("type") != "screw" or state != "threaded":
            continue
        screw = (d.get("bodies") or [None, None])[1]
        for j in (d.get("states") or {}).get("threaded", {}).get("joints") or []:
            prim = stage.GetPrimAtPath(j)
            if not prim or not prim.IsA(UsdPhysics.RevoluteJoint):
                continue
            J = UsdPhysics.Joint(prim)
            b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]
            b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
            if b1 != [screw] or not b0:
                continue
            _, f0, _, f1 = _joint_frames(stage, j)
            wp, wq = pose_mul(sc.usd_pose(screw), f1)
            # only a turn joint the screw's pose does not already meet (built loose): an aligned one is left as
            # exported -- re-framing it anyway unsettled 019fea63's geared carrier
            cp, cq = pose_mul(sc.usd_pose(b0[0]), f0)
            import numpy as np
            from doab_eval import qangle
            if float(np.linalg.norm(np.asarray(cp) - np.asarray(wp))) <= 0.005 and qangle(cq, wq) <= np.radians(5.0):
                continue
            lp, lq = pose_mul(pose_inv(*sc.usd_pose(b0[0])), (wp, wq))
            J.GetLocalPos0Attr().Set(Gf.Vec3f(*map(float, lp)))
            J.GetLocalRot0Attr().Set(Gf.Quatf(float(lq[3]), float(lq[0]), float(lq[1]), float(lq[2])))
            log.setdefault("reframed_turns", []).append(j)


def place_screw_carriers(stage, goal, sc, posed, log):
    """A screw's CARRIER (/root/Mechanisms/<screw>/carrier: threaded_slide to its host, threaded_turn to its screw)
    goes where its turn joint meets the screw as now placed (else where its slide meets the host), unless the goal
    poses it itself. Left at its build pose it tears the joints (z095's bolt carrier, 0.43 m away)."""
    from doab_eval import pose_inv, pose_mul, qmat

    for d in sc.mech.values():
        car = ((d.get("params") or {}).get("carrier") or {})
        cb = car.get("body") if isinstance(car, dict) else None
        if not cb or cb in posed or not stage.GetPrimAtPath(cb):
            continue
        host, screw = (d.get("bodies") or [None, None])[:2]
        mdir = "/root/Mechanisms/" + str(d.get("name")) + "/"
        placed, how = None, None
        jp = mdir + "threaded_slide"
        if host and stage.GetPrimAtPath(jp):
            # on its slide to the host (the frame the export joined it by), at the slide coordinate where the screw
            # now sits (its origin projected on the slide axis): the slide is free along its axis, and coordinate 0
            # leaves z095's bolt carrier 0.19 m off its bolt
            b0, f0, b1, f1 = _joint_frames(stage, jp)
            if (b0, b1) in ((host, cb), (cb, host)):
                fo, fc = (f0, f1) if b0 == host else (f1, f0)
                wp, wq = pose_mul(sc.usd_pose(host), fo)
                ax = qmat(wq)[:, 0]  # the prismatic axis is the joint frame's X
                x = 0.0
                if screw:
                    x = float((sc.usd_pose(screw)[0] - wp) @ ax)
                placed = pose_mul((wp + ax * x, wq), pose_inv(*fc))
                how = f"threaded_slide (x={x:+.4f} m)"
        if placed is None:
            continue
        set_world_pose(stage, cb, placed[0], placed[1])
        posed.add(cb)
        log.setdefault("carriers", {})[d.get("name")] = f"{cb} placed by {how}"


def _kabsch(A, B):
    """Rotation R and translation t with B ~ A @ R.T + t (least squares, proper rotation)."""
    import numpy as np

    ca, cb = A.mean(axis=0), B.mean(axis=0)
    H = (A - ca).T @ (B - cb)
    U, _, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, cb - R @ ca


def _quat_mul_R(R, q):
    """xyzw quaternion of R * rotation(q)."""
    import numpy as np

    from doab_eval import qmat

    M = R @ qmat(q)
    w = np.sqrt(max(1e-12, 1 + M[0, 0] + M[1, 1] + M[2, 2])) / 2
    x = (M[2, 1] - M[1, 2]) / (4 * w)
    y = (M[0, 2] - M[2, 0]) / (4 * w)
    z = (M[1, 0] - M[0, 1]) / (4 * w)
    n = np.linalg.norm([x, y, z, w])
    return np.array([x, y, z, w]) / n


def Usd_children(stage, path):
    p = stage.GetPrimAtPath(path)
    return [str(c.GetPath()) for c in p.GetChildren()] if p else []


def form_rope_patch(stage, d, rpp, state, sc) -> str:
    """A plug holding a ROD's patch (params.soft kind rope, no joints in any state: exported unjoined,
    so its joint is the controller's to make from params.soft). For the mated goal state, do what the controller does
    when it plugs: the patch capsule goes to its mated pose (its held nodes on their anchors in the rigid body's
    frame; two nodes fix all but the turn about their line, which is kept from the goal pose) and the exporter's
    rod-plug joint is formed there -- a FixedJoint <scope>/<mated>_0 rigid body -> capsule, break force / torque the
    mechanism's (usd_export _soft_join, as for a rod plug that starts joined). Any other state: that joint, if
    present, is disabled. (b1c4600e's cord plugs never formed in L1: tri2 10:20Z / tri1 2026-11-14)"""
    import numpy as np
    from pxr import Gf, Sdf, UsdPhysics

    from doab_eval import mat_to_q, qmat

    states = list(d.get("states") or {})
    mated = (d.get("break") or {}).get("from_state") or (states[0] if states else None)
    jpath = rpp.get("joint") or f"/root/Mechanisms/{d.get('name')}/{mated}_0"
    jprim = stage.GetPrimAtPath(jpath)
    if state != mated:
        if jprim and jprim.IsA(UsdPhysics.Joint):
            UsdPhysics.Joint(jprim).CreateJointEnabledAttr(False)
            return f"{state}: rod plug joint {jpath} disabled"
        return f"{state}: rod patch free (no joint)"
    rigid, cap = rpp["rigid"], rpp["capsule"]
    rprim = stage.GetPrimAtPath(rigid) if rigid and rigid != "/root" else None
    dynamic = bool(rprim) and rprim.HasAPI(UsdPhysics.RigidBodyAPI)
    pr, qr = sc.usd_pose(rigid) if rprim else (np.zeros(3), np.array([0, 0, 0, 1.0]))
    pc, qc = sc.usd_pose(cap)
    L, A = np.asarray(rpp["local"], float), np.asarray(rpp["anchors"], float)
    Rr, Rc = qmat(qr), qmat(qc)
    Rcb = Rr.T @ Rc  # the capsule's turn in the rigid body's frame as the goal put it
    if len(A) == 2:
        u, v = Rcb @ (L[1] - L[0]), A[1] - A[0]
        u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
        ax, c = np.cross(u, v), float(u @ v)
        sn = float(np.linalg.norm(ax))
        if sn < 1e-9:
            perp = np.cross(u, [1.0, 0, 0] if abs(u[0]) < 0.9 else [0, 1.0, 0])
            ax, ang = perp / np.linalg.norm(perp), (0.0 if c > 0 else math.pi)
        else:
            ax, ang = ax / sn, math.atan2(sn, c)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        R = (np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K) @ Rcb
    else:
        R, _ = _kabsch(L, A)
    t = A.mean(axis=0) - R @ L.mean(axis=0)
    Rw, pw = Rr @ R, pr + Rr @ t
    qw = mat_to_q(Rw)
    moved = float(np.linalg.norm(pw - pc))
    turned = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(Rc.T @ Rw) - 1) / 2))))
    set_world_pose(stage, cap, pw, qw)
    qb = mat_to_q(R)
    if jprim and jprim.IsA(UsdPhysics.Joint):
        joint = UsdPhysics.FixedJoint(jprim)
        how = "re-enabled"
    else:
        joint = UsdPhysics.FixedJoint.Define(stage, jpath)
        joint.CreateExcludeFromArticulationAttr(True)
        if dynamic:
            joint.CreateBody0Rel().SetTargets([Sdf.Path(rigid)])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, t)))
            joint.CreateLocalRot0Attr(Gf.Quatf(float(qb[3]), *map(float, qb[:3])))
        else:
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, pw)))
            joint.CreateLocalRot0Attr(Gf.Quatf(float(qw[3]), *map(float, qw[:3])))
        joint.CreateBody1Rel().SetTargets([Sdf.Path(cap)])
        joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        joint.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        brk = d.get("break") or {}
        if brk.get("force") is not None:
            joint.CreateBreakForceAttr(float(brk["force"]))
        if brk.get("torque") is not None:
            joint.CreateBreakTorqueAttr(float(brk["torque"]))
        how = "formed"
    joint.CreateJointEnabledAttr(True)
    # no contacts between the plug's capsule and its host while plugged: the plug end lies in the host's port, which
    # a hull collider does not have (as usd_export's screw-host filtering: "its shank lies in the host's bore").
    # b1c4600e: the base plug's held node is 3.4 mm inside phone_base's hull 00 at its mated place.
    filt = ""
    if rprim:
        rel = UsdPhysics.FilteredPairsAPI.Apply(stage.GetPrimAtPath(cap)).CreateFilteredPairsRel()
        if Sdf.Path(rigid) not in rel.GetTargets():
            rel.AddTarget(Sdf.Path(rigid))
        filt = f", {cap} filtered against {rigid}"
    return (f"{state}: rod plug joint {jpath} {how}{filt}; {cap} put at its mated pose (nodes {rpp['nodes']} on their anchors), "
            f"moved {moved * 1000:.1f} mm / {turned:.1f} deg from the goal pose")


def apply_goal(stage, manifest: dict, goal: dict, index_scene) -> dict:
    """Write goal poses / joint values / mechanism joint enables into the stage, before PhysX attaches."""
    import numpy as np
    from pxr import Sdf, UsdPhysics

    from doab_eval import pose_inv, pose_mul, qmat

    log = {"poses": {}, "joints": {}, "mechanisms": {}, "device_states": {}}
    sc = index_scene
    posed = set()
    for name, v in (goal.get("poses") or {}).items():
        if len(v) == 3:  # position only: keep the thing's current orientation
            v = list(v) + list(sc.usd_pose(sc.body_of(name) or sc.prim_of(name))[1])
        prim0 = sc.prim_of(name)
        subtree = sorted(b for b in sc.rigid if b.startswith(prim0 + "/")) if prim0 not in sc.rigid else []
        if sc.is_family(name) or len(subtree) > 1:
            # a chain of loose links, or an Xform holding several rigid bodies (a rod's segments: 39fc7ea2's ties):
            # the pose is its first body's; every body moves rigidly with it (moving one alone tears it apart)
            parts = sc.parts_of(name)
            if len(parts) == 1 and parts[0] not in sc.rigid and len(sc._links(parts[0])) > 1:
                links = sc._links(parts[0])  # a rod: all its segments, in order
            elif sc.is_family(name):
                links = [sc._body_of_path(p) or p for p in parts]
            else:
                links = [sc.body_of(name)] + [b for b in subtree if b != sc.body_of(name)]
            delta = pose_mul((np.asarray(v[:3], float), np.asarray(v[3:7], float)), pose_inv(*sc.usd_pose(links[0])))
            new = {b: pose_mul(delta, sc.usd_pose(b)) for b in links}
            for b, (pp, qq) in new.items():
                set_world_pose(stage, b, pp, qq)
                posed.add(b)
            log["poses"][name] = f"{len(links)} links moved rigidly with {links[0]}"
            sc.__dict__.setdefault("_goal_pose_body", {})[name] = links[0]  # grader v3 goal_settle: whose pose v is
            continue
        body = sc.body_of(name) or sc.prim_of(name)
        deform = sc.deformable_of(name)
        old = sc.usd_pose(body)
        set_world_pose(stage, body, v[:3], v[3:7])
        posed.add(body)
        log["poses"][name] = body
        sc.__dict__.setdefault("_goal_pose_body", {})[name] = body  # grader v3 goal_settle: whose pose v is
        if deform is not None:
            # the seal strips attached to this deformable's lips move with it (else they drag the lips back)
            delta = pose_mul((np.asarray(v[:3], float), np.asarray(v[3:7], float)), pose_inv(*old))
            moved = []
            for d in sc.mech.values():
                bag = (d.get("params") or {}).get("bag") or ((d.get("params") or {}).get("soft") or {}).get("path")
                if d.get("type") in ("seal", "stick") and bag and (bag == body or deform.startswith(bag)):
                    scope = "/root/Mechanisms/" + str(d.get("name")) + "/"
                    strips = [b for b in sc.rigid if b.startswith(scope)]
                    new = {b: pose_mul(delta, sc.usd_pose(b)) for b in strips}
                    for b, (pp, qq) in new.items():
                        set_world_pose(stage, b, pp, qq)
                        moved.append(b)
            if moved:
                log["poses"][name] = f"{body} (+ {len(moved)} seal strips moved with it)"
    sc._goal_posed = set(posed)  # bodies the goal placed explicitly (a seal strip given by path keeps its pose)
    shaped = apply_deformable_points(stage, goal, sc, log)
    if shaped:
        log["deformable_goal_shape"] = shaped
    for _pass in range(3):  # a nut's host is a bolt that is itself mated to a frame: repeat until the chain settles
      for name, state in (goal.get("mechanisms") or {}).items():
          d = sc.mech.get(name)
          if d is None:
              log["mechanisms"][name] = "no such mechanism"
              continue
          if d.get("type") in ("latch", "button", "switch"):
              log["device_states"][name] = state
              continue
          if d.get("type") == "plug" and not any(
                  (info or {}).get("joints") for info in (d.get("states") or {}).values()):
              from doab_eval import rope_patch
              rpp = rope_patch(stage, d)
              if rpp is not None:
                  log["mechanisms"][name] = form_rope_patch(stage, d, rpp, state, sc)
                  continue
          for s, info in (d.get("states") or {}).items():
              for j in info.get("joints") or []:
                  prim = stage.GetPrimAtPath(j)
                  if prim and prim.IsA(UsdPhysics.Joint):
                      UsdPhysics.Joint(prim).CreateJointEnabledAttr(s == state)
                      # the exporter authors a screw turn joint's damping 0 while disabled (customData
                      # rss:drive_damping holds it): enabling it without that leaves the threaded gear undamped and the
                      # screw winds itself out (fixer3, Video_c1b3 / 019fea63, 2026-11-13)
                      dd = prim.GetCustomDataByKey("rss:drive_damping")
                      if dd is not None:
                          UsdPhysics.DriveAPI.Apply(prim, "angular").CreateDampingAttr(float(dd) if s == state else 0.0)
          rp = (d.get("params") or {}).get("rel_pose")
          a, b = (d.get("bodies") or [None, None])[:2]
          joined = bool((d.get("states") or {}).get(state, {}).get("joints"))
          soft = ((d.get("params") or {}).get("soft") or {}).get("attachment")
          if not soft and (d.get("params") or {}).get("attachments"):
              att = d["params"]["attachments"]
              soft = att[0] if isinstance(att, list) and att and isinstance(att[0], str) else \
                  (att[0].get("path") if isinstance(att, list) and att and isinstance(att[0], dict) else None)
          if soft and stage.GetPrimAtPath(soft):
              attr = stage.GetPrimAtPath(soft).GetAttribute("omniphysics:attachmentEnabled")
              if attr:
                  attr.Set(state == ((d.get("break") or {}).get("from_state") or state))
          pts_ = (d.get("params") or {}).get("points") if d.get("type") == "seal" else None
          if joined and pts_:
              # a seal: EVERY strip pair to its own mated pose (top on bottom), not just the first
              # (0ebed0ea: the other pairs started apart and their closed joints tore)
              for pt in pts_:
                  pb0, pb1 = (pt.get("bodies") or [None, None])[:2]
                  prp = pt.get("rel_pose")
                  if pb0 and pb1 and prp and pb1 not in posed:
                      p0_, q0_ = sc.usd_pose(pb0)
                      p1_, q1_ = pose_mul((p0_, q0_), (np.asarray(prp["p"], float), np.asarray(prp["q"], float)))
                      set_world_pose(stage, pb1, p1_, q1_)
              log["mechanisms"][name] = f"{state}: joints enabled, {len(pts_)} strip pairs put at their mated poses"
          elif joined and rp and b and b not in posed:
              pa, qa = sc.usd_pose(a) if a and a != "/root" else (np.zeros(3), np.array([0, 0, 0, 1.0]))
              pb, qb = pose_mul((pa, qa), (np.asarray(rp["p"], float), np.asarray(rp["q"], float)))
              set_world_pose(stage, b, pb, qb)
              log["mechanisms"][name] = f"{state}: joints enabled, {b} put at its mated pose"
          else:
              log["mechanisms"][name] = f"{state}: joints of that state enabled, others disabled"
    place_screw_carriers(stage, goal, sc, posed, log)
    reframe_threaded_turns(stage, goal, sc, log)
    # joint graph (body0 -> [(body1, joint)]) for moving a joint's whole child subtree
    children = {}
    for jp in stage.Traverse():
        if jp.IsA(UsdPhysics.Joint):
            j = UsdPhysics.Joint(jp)
            b0, b1 = j.GetBody0Rel().GetTargets(), j.GetBody1Rel().GetTargets()
            if b0 and b1:
                children.setdefault(str(b0[0]), []).append(str(b1[0]))
    for jname, val in (goal.get("joints") or {}).items():
        try:
            path = sc.joint_prim(None, jname)
            key = sc.joint_key(path)
            # frame1 at the goal coordinate in frame0; the child body and every body below it in the joint tree
            # move by the same rigid transform (so the rest of the articulation stays consistent)
            p0, q0 = sc.usd_pose(key.body0) if key.body0 else (np.zeros(3), np.array([0, 0, 0, 1.0]))
            w0 = pose_mul((p0, q0), (np.asarray(key.f0[0]), np.asarray(key.f0[1])))
            ax = np.zeros(3)
            ax[key.axis] = 1.0
            if key.revolute:
                h = float(val) / 2
                rel = (np.zeros(3), np.array([*(ax * math.sin(h)), math.cos(h)]))
            else:
                rel = (ax * float(val), np.array([0, 0, 0, 1.0]))
            w1 = pose_mul(w0, rel)
            pb, qb = pose_mul(w1, pose_inv(np.asarray(key.f1[0]), np.asarray(key.f1[1])))
            old_b = sc.usd_pose(key.body1)
            delta = pose_mul((pb, qb), pose_inv(*old_b))
            subtree, todo = [], [key.body1]
            while todo:
                b = todo.pop()
                if b in subtree or b == key.body0:
                    continue
                subtree.append(b)
                todo.extend(children.get(b, []))
            new_poses = {b: pose_mul(delta, sc.usd_pose(b)) for b in subtree}  # read all before writing any
            for b, (pp, qq) in new_poses.items():
                set_world_pose(stage, b, pp, qq)
            prim = stage.GetPrimAtPath(path)
            kind = "angular" if key.revolute else "linear"
            goal_usd = math.degrees(float(val)) if key.revolute else float(val)
            drive = UsdPhysics.DriveAPI.Get(prim, kind)
            if drive and drive.GetTargetPositionAttr():
                drive.GetTargetPositionAttr().Set(goal_usd)
                if drive.GetTargetVelocityAttr():
                    drive.GetTargetVelocityAttr().Set(0.0)
            # PhysX takes an articulation joint's start coordinate from PhysicsJointStateAPI when authored
            st_pos = prim.GetAttribute(f"state:{kind}:physics:position")
            st_vel = prim.GetAttribute(f"state:{kind}:physics:velocity")
            if not st_pos:
                try:
                    from pxr import PhysxSchema  # noqa: F401
                    st = UsdPhysics.JointStateAPI.Apply(prim, kind) if hasattr(UsdPhysics, "JointStateAPI") else None
                    if st:
                        st_pos, st_vel = st.CreatePositionAttr(), st.CreateVelocityAttr()
                except Exception:  # noqa: BLE001
                    pass
            if st_pos:
                st_pos.Set(goal_usd)
            if st_vel:
                st_vel.Set(0.0)
            log["joints"][jname] = {"joint": path, "moved": subtree, "state_position": goal_usd,
                                    "drive_target": goal_usd if drive else None}
        except Exception as exc:  # noqa: BLE001
            log["joints"][jname] = f"not applied: {type(exc).__name__}: {exc}"
            log.setdefault("errors", []).append(f"joint goal {jname!r}: {exc}")
    # 2026-11-16 exporter attfilter (approved f7c proposal A, v2): a deformable attached to a rigid body does not collide
    # with that body while ANY of its attachments to it is on (customData rss:host_filter = host path; the exporter filters
    # only pairs on in the exported state). Switched per (src0, host) group AFTER all goal states are set, so several
    # attachments of one pair (019fea70's 5 membrane snaps) give the same answer in any order; same rule as mech_runtime's
    # _HostFilters. A pair filtered from the host side is a permanent design filter and is left alone.
    groups = {}
    for p in stage.Traverse():
        host = p.GetCustomDataByKey("rss:host_filter")
        r0 = p.GetRelationship("omniphysics:src0")
        if not host or not r0 or len(r0.GetTargets()) != 1:
            continue
        en = p.GetAttribute("omniphysics:attachmentEnabled")
        on = bool(en.Get()) if en and en.HasAuthoredValue() else True
        key = (r0.GetTargets()[0], Sdf.Path(str(host)))
        groups[key] = groups.get(key, False) or on
    for (src0, host), on in sorted(groups.items(), key=lambda kv: str(kv[0])):
        sp, hp = stage.GetPrimAtPath(src0), stage.GetPrimAtPath(host)
        if not sp or not hp:
            continue
        if hp.HasAPI(UsdPhysics.FilteredPairsAPI) and src0 in UsdPhysics.FilteredPairsAPI(hp).GetFilteredPairsRel().GetTargets():
            continue
        fp = UsdPhysics.FilteredPairsAPI.Apply(sp).CreateFilteredPairsRel()
        have = host in fp.GetTargets()
        if on and not have:
            fp.AddTarget(host)
        elif not on and have:
            fp.RemoveTarget(host)
        log.setdefault("host_filters", {})[f"{src0}|{host}"] = "on" if on else "off"
    return log


def render_png(stage, manifest, out_png: Path, budget_s=60.0) -> dict:
    """One RGB frame from the ego camera (else the first) via omni.replicator; skipped past the time budget."""
    t0 = time.time()
    try:
        from isaacsim.core.utils.extensions import enable_extension

        enable_extension("omni.replicator.core")
        import omni.kit.app
        import omni.replicator.core as rep

        cams = manifest.get("cameras") or []
        name = "ego" if "ego" in cams else (cams[0] if cams else None)
        cam = next((str(p.GetPath()) for p in stage.Traverse() if p.GetTypeName() == "Camera" and p.GetName() == name),
                   None) or next((str(p.GetPath()) for p in stage.Traverse() if p.GetTypeName() == "Camera"), None)
        if not cam:
            return {"skipped": "no camera in the stage"}
        res = (960, 720)
        try:
            cd = stage.GetPrimAtPath(cam).GetCustomDataByKey("rss") or {}
            if cd.get("resolution"):
                res = tuple(int(v) for v in cd["resolution"])
        except Exception:  # noqa: BLE001
            pass
        rp = rep.create.render_product(cam, res)
        ann = rep.AnnotatorRegistry.get_annotator("rgb")
        ann.attach([rp])
        app = omni.kit.app.get_app()
        data = None
        for _ in range(40):
            if time.time() - t0 > budget_s:
                return {"skipped": f"render over {budget_s} s", "camera": cam}
            rep.orchestrator.step(rt_subframes=4, delta_time=0.0, pause_timeline=True)
            data = ann.get_data()
            if data is not None and getattr(data, "size", 0) and data[..., :3].max() > 0:
                break
            app.update()
        from PIL import Image

        Image.fromarray(data[..., :3]).save(out_png)
        return {"png": str(out_png), "camera": cam, "resolution": list(res), "seconds": round(time.time() - t0, 1)}
    except Exception as exc:  # noqa: BLE001
        return {"skipped": f"{type(exc).__name__}: {exc}", "seconds": round(time.time() - t0, 1)}


def write_settled_goal(scene, pre, goal: dict, physx, settle_out: Path) -> dict:
    """grader v3 GOAL-SETTLE: the rested state as a goal file in goal.json's own format. poses: each goal pose's
    body (the one apply_goal posed: a chain's first link, else the thing's body) at its final PhysX pose; a static /
    non-simulated one keeps its value. A deformable named in poses or deformable_points: its final points as
    <name>_goal_points.npy (world frame; its pose entry kept, as the points are written after it). joints: re-measured
    coordinates. mechanisms / grain_points / other keys: copied (reported)."""
    import numpy as np

    settle_out = Path(settle_out)
    settle_out.mkdir(parents=True, exist_ok=True)
    new = {k: v for k, v in goal.items() if not str(k).startswith("_")}
    rep = {"poses": {}, "deformable_points": {}, "joints": {}, "copied": [], "errors": []}
    pose_body = getattr(pre, "_goal_pose_body", {}) or {}
    poses = {}
    for name, v in (goal.get("poses") or {}).items():
        body = pose_body.get(name)
        if scene.deformable_of(name) is not None:
            poses[name] = v
            rep["poses"][name] = "deformable: pose kept, rested points written"
            continue
        got = physx.get_rigidbody_transformation(body) if body and body in scene.rigid else None
        if not got or not got.get("ret_val"):
            poses[name] = v
            rep["poses"][name] = f"kept (not a simulated body: {body})"
            continue
        p, q = [float(x) for x in got["position"]], [float(x) for x in got["rotation"]]
        if not all(math.isfinite(x) for x in p + q):
            rep["errors"].append(f"pose {name}: non-finite")
            poses[name] = v
            continue
        poses[name] = [round(x, 6) for x in p + q]
        dp = float(np.linalg.norm(np.asarray(p) - np.asarray(v[:3], float)))
        da = None
        if len(v) >= 7:
            dot = abs(float(np.dot(np.asarray(q), np.asarray(v[3:7], float) / (np.linalg.norm(v[3:7]) or 1.0))))
            da = round(math.degrees(2 * math.acos(min(1.0, dot))), 3)
        rep["poses"][name] = {"body": body, "moved_m": round(dp, 5), "turned_deg": da}
    if goal.get("poses") is not None:
        new["poses"] = poses
    dnames = list(goal.get("deformable_points") or {}) + [n for n in (goal.get("poses") or {})
                                                          if scene.deformable_of(n) is not None]
    dps = dict(goal.get("deformable_points") or {})
    for name in dict.fromkeys(dnames):
        try:
            P = np.asarray(scene.deform_points(scene.deformable_of(name)), float)
            if not np.all(np.isfinite(P)):
                raise ValueError("non-finite points")
            fn = f"{name}_goal_points.npy"
            np.save(str(settle_out / fn), P)
            old = dps.get(name) or {}
            dps[name] = {"file": fn, "frame": "world", "n": int(len(P)),
                         "source": f"goal_settle (rested from {old.get('file') or old.get('source') or 'pose'})"}
            W = (getattr(pre, "goal_shape_written", {}) or {}).get(name)
            rep["deformable_points"][name] = {"n": int(len(P)), "file": fn, **(
                {"p95_moved_from_written_m": round(float(np.quantile(np.linalg.norm(P - np.asarray(W), axis=1), 0.95)), 5)}
                if W is not None and len(W) == len(P) else {})}
        except Exception as exc:  # noqa: BLE001
            rep["errors"].append(f"deformable_points {name}: {type(exc).__name__}: {exc}")
    if dps:
        new["deformable_points"] = dps
    if goal.get("joints"):
        js = {}
        for jn, val in goal["joints"].items():
            try:
                q, _ = scene.joint_position(None, jn)
                js[jn] = round(float(q), 6)
                rep["joints"][jn] = {"goal": val, "rested": js[jn]}
            except Exception as exc:  # noqa: BLE001
                js[jn] = val
                rep["errors"].append(f"joint {jn}: kept ({type(exc).__name__}: {exc})")
        new["joints"] = js
    rep["copied"] = sorted(k for k in new if k not in ("poses", "deformable_points", "joints"))
    if goal.get("grain_points"):
        rep["errors"].append("grain_points copied unchanged (Newton grains are not simulated by PhysX here)")
    (settle_out / "goal.json").write_text(json.dumps(new, indent=2))
    return rep


def run(bundle: Path, twin: Path, out: Path, seconds: float, goal: dict | None, render: bool, sample_dt: float,
        gpu=None, mode="level1", eval_spec: dict | None = None, app=None, settle_out=None) -> dict:
    import numpy as np

    own_app = app is None  # a warm worker (warm_worker.py) passes its long-lived SimulationApp
    if own_app:
        app = start_app(gpu)
    result: dict = {"mode": mode, "bundle": str(bundle), "twin": str(twin), "seconds": seconds}
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from pxr import UsdUtils

        import doab_eval as de

        if eval_spec:  # an Isaac-native eval package: --task task_rss.json --info doab_info.json, no twin
            manifest, checks, info = de.eval_package(bundle, eval_spec["task"], eval_spec["info"])
            twin = bundle
        else:
            manifest = json.loads((bundle / "manifest.json").read_text())
            task = json.loads((twin / "task.json").read_text())
            checks = (task.get("success") or {}).get("checks") or []
            info = de.load_twin_info(twin, bundle=bundle)
        # grader v3 opt-in keys ({} for every task written before: nothing below changes for it)
        v3 = v3_options(json.loads(Path(eval_spec["task"]).read_text()) if eval_spec else task)
        settle_s = float(v3.get("settle_s", SETTLE_S))
        detail_checks = list(v3.get("detail_checks") or [])
        if "settle_s" in v3:
            hold_max = max([float(c.get("hold_s") or 0.0) for c in checks + detail_checks] + [0.0])
            seconds = max(seconds, settle_s + (hold_max if mode == "start" else max(POST_SETTLE_S, hold_max)))
        if v3 or mode in ("negative_control", "goal_settle"):
            result["grader_v3"] = {"options": sorted(v3), "settle_s": settle_s, "seconds_run": seconds,
                                   "n_detail_checks": len(detail_checks),
                                   "n_level2_checks_v3": len(v3.get("level2_checks_v3") or [])}
        used = {str((c.get("args") or {}).get(k)) for c in checks for k in ("a", "b")}
        if any(c.get("measure") in getattr(de, "V3_MEASURES", ()) for c in checks):
            used |= {str(n) for c in checks for n in de.v3_check_names(c, info)}  # counted items: same name guards
        result["name_map_issues"] = {n: v for n, v in (info.get("pose_map_issues") or {}).items() if n in used}
        if info.get("pose_map_error"):
            result["name_map_error"] = info["pose_map_error"]
        stage = open_stage(bundle / manifest["stage"], use_context=render)
        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)  # name index only (USD poses)
        if goal:
            result["goal_applied"] = apply_goal(stage, manifest, goal, pre)
        # snap_hold (2026-11-29): rigid snap / join / plug welds as force-capped holds, not PhysX breakForce welds (which
        # break on one step's impulse / dt: a 0.2 mm landing). In memory, before attach_stage; see snap_hold.py
        import snap_hold as _snap_hold
        _held = _snap_hold.soften_snap_welds(stage, manifest)
        if _held:
            result["snap_hold"] = _held
        _fric = _snap_hold.coulomb_joint_friction(stage, manifest)  # passive joints: frictionloss as a Coulomb effort
        if _fric:
            result["joint_friction"] = _fric
        try:  # crease: a paper / cardboard sheet bent past its yield keeps the bend (rss_isaac_export/crease.py); PhysX
            # takes a rest shape only when it parses the stage, so this runs before attach_stage
            sys.path.insert(0, str(Path.home() / "rss/rss_real2sim_pipeline"))
            from rss_isaac_export import crease_runtime as _crease
            _creased = _crease.apply_before_attach(stage)
            if _creased:
                result["creased"] = _creased
        except ImportError as exc:
            # no crease runtime here: harmless only if nothing on the stage creases; a marked sheet would run
            # elastic (raw_7543's flaps snap shut in 40 ms) -- refused, never run as if creased
            marked = [str(p.GetPath()) for p in stage.Traverse()
                      if p.GetAttribute("rss:crease:yieldAngle") and float(p.GetAttribute("rss:crease:yieldAngle").Get() or 0) > 0]
            if marked:
                raise RuntimeError(f"crease runtime unavailable ({exc}) but {len(marked)} sheet(s) are marked creasing: "
                                   f"{marked[:3]}")
        vbp = volume_bind_pose(stage)  # every volume body keeps its rest shape whatever its start (export or goal)
        result["volume_bind_pose"] = {"n": len(vbp["bound"]), "rescale_avoided": {d["prim"]: d["parse_scale_avoided"]
                                      for d in vbp["bound"] if abs(d["parse_scale_avoided"] - 1.0) > 1e-3},
                                      "skipped": vbp["skipped"] or None}
        if vbp.get("unbound_rescaled"):
            # a volume body left without a bind pose whose start extent differs from its rest: PhysX would rescale its
            # rest shape and mass at parse -- refused, never simulated as a silently resized body (evaluator 2)
            raise RuntimeError(f"volume body without a bind pose would be rescaled at parse: {vbp['unbound_rescaled']}")
        # tri4 45889e3c (2026-11-16): a goal device_state of a SWITCH also sets the switch's drive target, as the stage's
        # own controller does when it flips (the exporter's over-centre spring: target_on_rad while on, target_off_rad while
        # off, params.isaac). Was: only the state label was recorded, the drive kept its export target, so a rocker posed
        # 'on' sprang back to 'off' during the settle and an 'on' goal could never be shown. Before attach: PhysX parses it.
        from pxr import UsdPhysics  # noqa: F811
        _sw = {}
        for _name, _state in ((result.get("goal_applied") or {}).get("device_states") or {}).items():
            _d = next((d for d in (manifest.get("mechanisms") or []) if d.get("name") == _name), None)
            if not _d or _d.get("type") != "switch":
                continue
            _p = _d.get("params") or {}
            _tg = (_p.get("isaac") or {}).get(f"target_{_state}_rad")
            _jp = (_p.get("joint") or [None])[0]
            _jprim = stage.GetPrimAtPath(_jp) if _jp else None
            if _tg is None or not _jprim or not _jprim.IsValid() or not _jprim.HasAPI(UsdPhysics.DriveAPI, "angular"):
                _sw[_name] = f"not retargeted: state {_state!r}, target {_tg}, joint {_jp}"
                continue
            _dr = UsdPhysics.DriveAPI(_jprim, "angular")
            _old = _dr.GetTargetPositionAttr().Get()
            _dr.GetTargetPositionAttr().Set(float(math.degrees(float(_tg))))
            _sw[_name] = {"state": _state, "joint": _jp, "drive_target_deg": round(math.degrees(float(_tg)), 4),
                          "export_target_deg": None if _old is None else round(float(_old), 4)}
        if _sw:
            result["switch_drive_targets"] = _sw
        cache = UsdUtils.StageCache.Get()
        sid = cache.GetId(stage)
        stage_id = (sid if sid.IsValid() else cache.Insert(stage)).ToLongInt()
        sim.attach_stage(stage_id)
        scene = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        scene.deform_ref = pre.deform_ref  # deformables' START shapes (before any goal), for upright
        scene.goal_shape_written = getattr(pre, "goal_shape_written", {})  # goal shapes as written (pre-settle)
        scene.deform_ref_pose = getattr(pre, "deform_ref_pose", {})  # and their START frames (a soft cavity's frame)
        breaks = []
        try:
            from omni.physx.bindings._physx import SimulationEvent

            def _payload(item):
                """A carb.dictionary Item as a plain dict (dict(item) raises TypeError on it), joint paths decoded."""
                d = None
                for getter in ("get_dict", "get_dict_copy"):
                    try:
                        d = dict(getattr(item, getter)())
                        break
                    except Exception:  # noqa: BLE001
                        pass
                if d is None:
                    d = {}
                    try:
                        for k in item.get_keys():
                            d[k] = item[k]
                    except Exception:  # noqa: BLE001
                        d = {"raw": str(item)}
                out = {}
                for k, v in d.items():
                    if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, int) for x in v):
                        try:
                            from pxr import PhysicsSchemaTools

                            v = str(PhysicsSchemaTools.decodeSdfPath(v[0], v[1]))
                        except Exception:  # noqa: BLE001
                            pass
                    out[k] = v if isinstance(v, (str, int, float, bool)) else str(v)
                return out

            def _on(ev):
                try:
                    if ev.type == int(SimulationEvent.JOINT_BREAK):
                        p = _payload(ev.payload)
                        breaks.append(p)
                        for v in p.values():
                            if isinstance(v, str) and v.startswith("/"):
                                scene.broken_joints.add(v)
                except Exception as exc:  # noqa: BLE001
                    breaks.append({"error_reading_payload": f"{type(exc).__name__}: {exc}"})

            sub = physx.get_simulation_event_stream_v2().create_subscription_to_pop(_on)
        except Exception as exc:  # noqa: BLE001
            sub = None
            result["joint_break_events"] = f"unavailable: {exc}"
        for name, state in ((result.get("goal_applied") or {}).get("device_states") or {}).items():
            if not scene.set_device_state(name, state):
                result.setdefault("goal_not_applied", []).append(name)
        hz = float(manifest.get("physics_hz") or 120)
        dt, t = 1.0 / hz, 0.0
        n = int(math.ceil(seconds * hz))
        every = max(1, int(round(sample_dt * hz)))
        bodies = sorted(scene.rigid)
        tracker = de.HoldTracker(checks)
        dtracker = de.HoldTracker(detail_checks) if detail_checks else None  # grader v3: scored, never gates
        settle_pos, max_move, finite = None, {}, True
        shaped = list((result.get("goal_applied") or {}).get("deformable_goal_shape") or [])
        shaped_prims = {nm: scene.deformable_of(nm) for nm in shaped}
        def_settle, def_drift = None, {}
        t_wall = time.time()
        for i in range(n + 1):
            if i:
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                scene.on_step(t)
            if i % every == 0 or i == n:
                scene.sample(t)
                tracker.add(t, scene.measure_all(checks))
                if dtracker is not None:
                    dtracker.add(t, scene.measure_all(detail_checks))
                pos = {}
                for b in bodies:
                    got = physx.get_rigidbody_transformation(b)
                    if got and got.get("ret_val"):
                        pos[b] = np.array(got["position"], float)
                if not all(np.all(np.isfinite(v)) for v in pos.values()):
                    finite = False
                if settle_pos is None and t >= settle_s - 1e-9:
                    settle_pos = pos
                if settle_pos is not None and shaped:
                    cur = {nm: scene.deform_points(pp) for nm, pp in shaped_prims.items()}
                    if def_settle is None:
                        def_settle = cur
                    else:
                        for nm, P in cur.items():
                            dd = np.linalg.norm(P - def_settle[nm], axis=1)
                            def_drift[nm] = np.maximum(def_drift.get(nm, 0.0), dd)
                if settle_pos is not None:
                    for b, v in pos.items():
                        if b in settle_pos:
                            d = float(np.linalg.norm(v - settle_pos[b]))
                            max_move[b] = max(max_move.get(b, 0.0), d if math.isfinite(d) else float("inf"))
        result["sim_wall_s"] = round(time.time() - t_wall, 1)
        if mode == "start":
            rec = tracker.verdict(window_from=0.0)
            # a speed check at the start is judged after the same settle the goal test gets: the first steps' contact
            # settling transient (0.02-0.06 m/s in GX011216's bands, final 1e-3) is not the start state moving
            # (fixer 4c 2026-11-13)
            rs = tracker.verdict(window_from=settle_s)
            for k, c in enumerate(checks):
                if c.get("measure") == "speed" and rs[k].get("n_samples"):
                    rec[k] = {**rs[k], "start_window_from_s": settle_s}
            t0 = [{"value": s[0][1]["value"], "pass": s[0][1]["pass"]} for s in tracker.samples]
            for r, z in zip(rec, t0):
                r["t0"] = z
                hs = r["check"].get("holds_at_start")
                r["holds_at_start"] = hs
                r["agrees_with_holds_at_start"] = None if (r["pass"] is None or hs is None) else (r["pass"] == bool(hs))
                if (r.get("detail") or {}).get("history_deferred"):
                    # holds_at_start was written with the history condition in it (a lift not yet made, a contact
                    # sequence not yet run); the final-state part alone may well hold at the start
                    r["agrees_with_holds_at_start"] = None
                    r["agreement_note"] = "history args deferred to Level 2: holds_at_start includes them"
        else:
            rec = tracker.verdict()
        worst = sorted(max_move.items(), key=lambda kv: -kv[1])[:8]
        # a seal's strips ride a deformable's lips: judged with the deformable, not as rigid bodies (as isaac_check)
        seal_scopes = ["/root/Mechanisms/" + str(d.get("name")) + "/" for d in (manifest.get("mechanisms") or [])
                       if d.get("type") in ("seal", "stick")]
        strips = {b for b in max_move if any(b.startswith(sc_) for sc_ in seal_scopes)}
        result["seal_strip_motion_after_settle"] = sorted(((round(max_move[b], 5), b) for b in strips), reverse=True)[:8]
        # a rope / cable segment keeps sagging a little under a new solver: isaac_check's 50 mm rope tolerance
        rope = set(manifest.get("rope_bodies") or [])
        # a screw's CARRIER (params.carrier.body: collider-less, gravity-off helper on threaded_slide/threaded_turn) is
        # judged with its screw and host, which are rigid bodies checked here, not as a body of its own: a loose
        # screw's carrier floats free along its slide axis with nothing damping it (Video_74b66f: 8 g carrier drifts
        # 20-86 mm while every physical body settles within 3.1 mm) -- reported, as seal strips are (tri2 2026-11-14)
        carriers = set()
        for d in (manifest.get("mechanisms") or []):
            car = ((d.get("params") or {}).get("carrier") or {}) if d.get("type") == "screw" else {}
            if isinstance(car, dict) and car.get("body"):
                carriers.add(car["body"])
        carriers &= set(max_move)
        result["screw_carrier_motion_after_settle"] = sorted(((round(max_move[b], 5), b) for b in carriers),
                                                             reverse=True)[:8]
        moved = [b for b, d in max_move.items() if b not in strips and b not in carriers
                 and not d <= (ROPE_MOVE_TOL_M if b in rope else MOVE_TOL_M)]
        result.update(
            checks=rec,
            unmeasurable=[{"i": i, "measure": r["check"].get("measure"), "args": r["check"].get("args"),
                           "why": r.get("unmeasurable")} for i, r in enumerate(rec) if r["pass"] is None
                          and not ((r.get("detail") or {}).get("history_deferred")
                                   and not (r.get("detail") or {}).get("unmeasurable"))],
            # a check whose only open part is deferred history (pass None + history_deferred, nothing unmeasurable)
            # does not fail the goal state
            checks_pass=all(r["pass"] is True or (r["pass"] is None and (r.get("detail") or {}).get("history_deferred")
                                                  and not (r.get("detail") or {}).get("unmeasurable"))
                            for r in rec) if rec else None,
            finite=finite,
            bodies_moved_over_20mm_after_settle=moved,
            worst_motion_after_settle=[{"body": b, "m": round(d, 5)} for b, d in worst],
            joint_breaks=breaks,
        )
        result["stable"] = finite and not moved
        if shaped:
            # a goal SHAPE for a deformable (reported separately): its vertices must stay put after the settle, and
            # its film must not run through what it holds (the containment checks' a for b = it)
            result["deformable_goal_shape"] = shaped
            drift = {}
            for nm, dd in def_drift.items():
                dd = np.asarray(dd, float)
                drift[nm] = {"median_m": round(float(np.median(dd)), 5), "p95_m": round(float(np.quantile(dd, 0.95)), 5),
                             "max_m": round(float(dd.max()), 5)}
            result["deformable_goal_drift"] = drift
            drift_ok = all(v["p95_m"] <= DEFORM_DRIFT_TOL_M for v in drift.values())
            # the settle itself can wreck the goal shape before the post-settle reference is taken (fixer 4c
            # 2026-11-13, GX011151: a strained TetMesh collapses to a uniformly shrunk copy, every tet at 0.53 of
            # its volume, while post-settle drift reads ~1 mm): compare the end shape with the WRITTEN shape
            written = {}
            for nm, pp in shaped_prims.items():
                Wg = (getattr(scene, "goal_shape_written", {}) or {}).get(nm)
                if Wg is None:
                    continue
                written[nm] = _written_shape_report(scene, pp, np.asarray(Wg, float))
            result["deformable_goal_vs_written"] = written
            collapsed = sorted(nm for nm, v in written.items() if v.get("collapsed"))
            if collapsed:
                result["deformable_goal_collapsed"] = collapsed
            drift_ok = drift_ok and not collapsed
            pen = {}
            for nm, pp in shaped_prims.items():
                film = scene.deform_points(pp)
                for c in checks:
                    ar = c.get("args") or {}
                    if c.get("measure") == "containment" and ar.get("b") == nm and isinstance(ar.get("a"), str) \
                            and scene.deformable_of(ar["a"]) is None:
                        try:
                            k = int(scene._film_inside_item(ar["a"], film))
                        except Exception as exc:  # noqa: BLE001
                            k = f"unmeasurable: {exc}"
                        pen.setdefault(nm, {})[ar["a"]] = k
            result["deformable_goal_interpenetration"] = pen
            pen_ok = all(v == 0 for d in pen.values() for v in d.values())
            result["deformable_goal_ok"] = bool(drift_ok and pen_ok)
            result["stable"] = result["stable"] and drift_ok
        result["pass"] = bool(result["checks_pass"]) and result["stable"] and result.get("deformable_goal_ok", True)
        if info.get("pose_map_error"):
            # the pose-matched name map failed: a name the checks use that resolved by a FALLBACK (position / order /
            # alias) may be the wrong thing -- the verdict is not a verification (2026-11-13; ~170 scenes)
            used = sorted({str((c.get("args") or {}).get(k)) for c in checks for k in ("a", "b")
                           if isinstance((c.get("args") or {}).get(k), str)})
            if any(c.get("measure") in getattr(de, "V3_MEASURES", ()) for c in checks):  # grader v3: counted items too
                used = sorted(set(used) | {str(n) for c in checks for n in de.v3_check_names(c, info)})
            fb = {n: scene._kind.get(n) for n in used
                  if scene._kind.get(n) in ("articulation_by_at", "articulation_by_order", "alias")}
            result["pose_map_error"] = info["pose_map_error"]
            if fb:
                result["name_map_degraded"] = {"names_by_fallback": fb}
                result["pass"] = False
                result["verdict_note"] = "NOT VERIFIED: name map degraded (pose map failed; names resolved by fallback)"
            else:
                result["name_map_note"] = "pose map failed, but every checked name resolved exactly (no fallback used)"
        if mode == "level1" and goal and goal.get("grain_points") and os.environ.get("DOAB_NEWTON_GRAIN") == "1":
            # granular fill_fraction checks: PhysX ignores the Newton MPM grains, so newton_level1.py (grain-L1 agent)
            # poses goal["grain_points"] with the bodies at their FINAL PhysX poses, settles them in Newton and
            # replaces those checks' records (Isaac's kept under "isaac"); result["granular"], verdict merged.
            import newton_level1 as nl1

            final = {}
            for b in bodies:
                got = physx.get_rigidbody_transformation(b)
                if got and got.get("ret_val"):
                    final[b] = [*map(float, got["position"]), *map(float, got["rotation"])]
            nl1.merge_into(result, nl1.run_subprocess(bundle, twin, goal, out, final, eval_spec=eval_spec))
            if result.get("name_map_degraded"):
                result["pass"] = False  # merge_into recomposes pass; a degraded name map still is no verification
        deferred = [{"i": i, "measure": r["check"].get("measure"), "deferred": (r.get("detail") or {}).get("history_deferred")}
                    for i, r in enumerate(rec) if (r.get("detail") or {}).get("history_deferred")]
        if deferred:
            result["needs_level2_history"] = True
            result["history_deferred_checks"] = deferred
        if (result.get("goal_applied") or {}).get("errors"):
            result["goal_errors"] = result["goal_applied"]["errors"]
            result["pass"] = False  # a goal that could not be applied as written is no verdict
        # ---- grader v3 reports (only for a task / mode that opts in)
        if dtracker is not None:
            drec = dtracker.verdict(window_from=0.0) if mode == "start" else dtracker.verdict()
            npass = sum(1 for r in drec if r["pass"] is True)
            result["detail_checks"] = drec
            result["detail_score"] = {"passed": npass, "total": len(drec),
                                      "unmeasurable": sum(1 for r in drec if r["pass"] is None),
                                      "score": round(npass / len(drec), 4), "note": "scored, never part of pass"}
        if "level2_checks_v3" in v3:
            result["level2_checks_v3"] = {"n": len(v3["level2_checks_v3"]),
                                          "status": "pending (Level 2: not measured by Level 1)"}
        if mode == "negative_control":
            result["negative_control"] = negative_control_report(rec)
            result["start_state_checks_pass"] = result.get("checks_pass")
            result["pass"] = result["negative_control"]["ok"]  # here: the START state fails every CORE check
        if mode == "goal_settle":
            gs = write_settled_goal(scene, pre, goal or {}, physx, Path(settle_out))
            gs.update(core_hold_on_rested=result.get("checks_pass"), stable=result.get("stable"),
                      seconds=seconds, failing=[(i, r["check"].get("measure"), (r["check"].get("args") or {}).get("a"),
                                                 r.get("value")) for i, r in enumerate(rec) if r["pass"] is not True])
            result["goal_settle"] = gs
            (Path(settle_out) / "goal_settle_report.json").write_text(json.dumps(gs, indent=2, default=str))
        if sub is not None:
            sub.unsubscribe()
        if render:
            final = {b: physx.get_rigidbody_transformation(b) for b in bodies}
            sim.detach_stage()
            for b, got in final.items():
                if got and got.get("ret_val"):
                    try:
                        set_world_pose(stage, b, got["position"], got["rotation"], zero_velocity=False)
                    except Exception:  # noqa: BLE001
                        pass
            result["render"] = render_png(stage, manifest, out / f"{mode}_goal.png")
        else:
            sim.detach_stage()
    except Exception as exc:  # noqa: BLE001
        import traceback

        result.update(error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc()[-3000:], **{"pass": False})
    out.mkdir(parents=True, exist_ok=True)
    fn = out / RESULT_FILES.get(mode, "measure_start.json")
    fn.write_text(json.dumps(result, indent=2, default=str))
    summary = {k: result.get(k) for k in ("pass", "checks_pass", "stable", "finite", "error", "sim_wall_s")}
    summary["checks"] = [(r["check"].get("measure"), (r["check"].get("args") or {}).get("a"), r["value"], r["pass"])
                         for r in result.get("checks", [])]
    print("DOAB_RESULT " + json.dumps(summary, default=str), flush=True)
    try:  # a warm worker reuses the app: drop this job's stage from the cache
        from pxr import UsdUtils

        if "stage" in dir() and stage is not None:
            UsdUtils.StageCache.Get().Erase(stage)
    except Exception:  # noqa: BLE001
        pass
    if own_app:
        app.close()
    return result


def _cold_run():
    """run in this process, not the warm worker: DOAB_NO_WARM, or a pose-map limit set for THIS run (the worker
    imported doab_eval with its own environment, so the limit would never reach it -- Release N, fixer 6)"""
    return bool(os.environ.get("DOAB_NO_WARM") or os.environ.get("DOAB_POSE_MAP_TIMEOUT_S")
                or os.environ.get("DOAB_POSE_MAP_RETRY_TIMEOUT_S"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--twin", help="RoboSimStudio twin folder (or use --task/--info for an Isaac-native package)")
    ap.add_argument("--task", help="eval package mode: task_rss.json")
    ap.add_argument("--info", help="eval package mode: doab_info.json")
    ap.add_argument("--goal", help="goal.json (required except with --negative-control)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, default=2.0)
    ap.add_argument("--sample-dt", type=float, default=0.05)
    ap.add_argument("--snapshot", action="store_true", help="render one PNG of the settled goal (slow: loads the renderer)")
    ap.add_argument("--gpu", type=int, default=None)
    ap.add_argument("--negative-control", action="store_true",
                    help="grader v3: judge the CORE checks on the START state (no goal); writes negative_control.json")
    ap.add_argument("--settle-out", default=None,
                    help="grader v3 goal-settle: write the rested goal state into this dir (see goal_settle.py)")
    a = ap.parse_args(argv)
    mode = "level1"
    if a.negative_control:
        if a.goal or a.settle_out:
            ap.error("--negative-control takes no --goal / --settle-out (it judges the start state)")
        goal, mode = None, "negative_control"
    else:
        if not a.goal:
            ap.error("--goal is required")
        goal = json.loads(Path(a.goal).read_text())
        goal["_dir"] = str(Path(a.goal).resolve().parent)  # deformable_points files are relative to the goal
        if a.settle_out:
            mode = "goal_settle"
    ev = {"task": Path(a.task).resolve(), "info": Path(a.info).resolve()} if a.task else None
    if not ev and not a.twin:
        ap.error("--twin, or --task and --info")
    kw = dict(bundle=Path(a.bundle).resolve(), twin=Path(a.twin).resolve() if a.twin else None,
              out=Path(a.out).resolve(), seconds=max(2.0, a.seconds), goal=goal, render=a.snapshot,
              sample_dt=a.sample_dt, gpu=a.gpu, mode=mode, eval_spec=ev)
    if mode == "goal_settle":
        kw["settle_out"] = Path(a.settle_out).resolve()
    r = None
    if not a.snapshot and not _cold_run() and mode == "level1":  # grader v3 modes always run cold (their own args)
        import warm_client

        r = warm_client.submit(kw)  # None when no warm worker is up (or it failed): run cold
    if r is None:
        if not _cold_run():
            import warm_client  # noqa: F811  (a grader v3 mode skipped the submit above)

            warm_client.cold_reexec_if_slotless()
        r = run(**kw)
    return 0 if r.get("pass") else 1


if __name__ == "__main__":
    sys.exit(main())
