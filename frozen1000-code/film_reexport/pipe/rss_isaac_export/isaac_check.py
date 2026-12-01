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
DEFORM_MOTION_TOL_M = 0.1  # a soft piece's largest point motion at rest (2026-11-06: before, only drops counted)
# Near pass: a scene that misses a tolerance by at most this factor still passes, marked "tolerance": "relaxed"
# (strict_ok False) so it can be told apart. Anything further off fails.
RELAX = 1.5
DEFORM_SAMPLE_S = 0.25  # dev 2026-11-07: deformable points are sampled this often for their peak motion
DEFORM_START_EXTENT_M = 10.0  # dev 2026-11-07: a soft piece wider than this at t=0 reached the stage blown up
NEAR = 0.8  # "near the bar": at least this share of the relaxed tolerance (reported, never failed on)
MECH_REL_TOL_M = 2e-3  # a joined mechanism's two bodies may move this far relative to each other at rest
MECH_REL_TOL_RAD = 0.02
MECH_BREAK_MARGIN = 3.0  # a break force must be at least this many times the lighter held side's weight
G = 9.81


def mechanism_static_checks(stage, manifest: dict) -> list[dict]:
    """Per rss-mechanism/1 descriptor, what the stage says at t=0 (no simulation).

    * exactly the initial state's joints are enabled (``physics:jointEnabled``; unauthored is enabled), every
      other state's disabled -- a free initial state has no joints, so then none is enabled;
    * every joint the descriptor names exists and is a physics joint;
    * a break force is at least ``MECH_BREAK_MARGIN`` x the weight of the lighter held side (a static side is
      not held): below that the part's own weight, a nudge or PhysX's settling pops it. A seal's bodies are its
      first point's strips; a stick's break force is one bond's (its bonds are an attachment): not checked.
    """
    from pxr import UsdPhysics

    out = []
    for d in manifest.get("mechanisms", []) or []:
        r = {"name": d.get("name"), "type": d.get("type"), "initial_state": d.get("initial_state"), "errors": []}
        enabled_states = set()
        for state, info in (d.get("states") or {}).items():
            for j in info.get("joints", []):
                prim = stage.GetPrimAtPath(j)
                if not prim or not prim.IsA(UsdPhysics.Joint):
                    r["errors"].append(f"{j}: not a physics joint in the stage")
                    continue
                attr = UsdPhysics.Joint(prim).GetJointEnabledAttr()
                if attr.Get() if attr and attr.HasAuthoredValue() else True:
                    enabled_states.add(state)
        init = d.get("initial_state")
        want = {init} if (d.get("states") or {}).get(init, {}).get("joints") else set()
        r["enabled_states_t0"] = sorted(enabled_states)
        r["initial_state_only_enabled"] = enabled_states == want
        if enabled_states != want:
            r["errors"].append(f"states enabled at t=0: {sorted(enabled_states)}; want {sorted(want)}")
        masses = []
        for b in d.get("bodies") or []:
            prim = stage.GetPrimAtPath(b) if b else None
            if prim and prim.HasAPI(UsdPhysics.RigidBodyAPI) and not UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get():
                mass = UsdPhysics.MassAPI(prim).GetMassAttr().Get() if prim.HasAPI(UsdPhysics.MassAPI) else None
                if mass:
                    masses.append(float(mass))
        soft = (d.get("params") or {}).get("soft") or {}
        if soft.get("mass_kg"):
            # a soft part held by an attachment (a sheet, a sponge): no rigid body to read, its mass is the export's
            masses.append(float(soft["mass_kg"]))
        if soft.get("attachment"):
            # its patch's attachment is on exactly when it starts joined (it is no joint, so no state lists it)
            att = stage.GetPrimAtPath(soft["attachment"])
            on = att.GetAttribute("omniphysics:attachmentEnabled") if att else None
            want_on = init == (d.get("break") or {}).get("from_state")
            r["soft_attachment_enabled"] = bool(on.Get()) if on else None
            if not att or not on or bool(on.Get()) != want_on:
                r["errors"].append(f"{soft['attachment']}: attachment enabled {r['soft_attachment_enabled']}, "
                                   f"want {want_on}")
        if d.get("type") == "latch":
            r["latch"] = latch_static_check(stage, d, r["errors"])
        lighter = min(masses) if masses else None
        force = (d.get("break") or {}).get("force")
        if d.get("type") == "stick":
            # a stick's break force is one bond's, and its bonds are an attachment (no joint carries a body)
            force = None
        r["lighter_held_mass_kg"] = lighter
        r["break_force_n"] = force
        if force is not None and lighter is not None:
            r["break_force_over_weight"] = round(float(force) / (lighter * G), 3)
            r["break_force_ok"] = float(force) >= MECH_BREAK_MARGIN * lighter * G
            if not r["break_force_ok"]:
                r["errors"].append(f"break force {force} N < {MECH_BREAK_MARGIN} x {lighter * G:.3f} N "
                                   "(the lighter held side's weight)")
        else:
            r["break_force_ok"] = True
        out.append(r)
    return out


def latch_static_check(stage, d: dict, errors: list) -> dict:
    """An rss.latch (no joint, no break of its own): the key it reads and its screen's looks are in the stage.

    Its key joint is a physics joint, every screen prim and every look's material exists, the scope carries the
    initial state (``rss:latch:state``), and each screen prim is bound to the initial state's material.
    """
    from pxr import UsdPhysics, UsdShade

    isaac = (d.get("params") or {}).get("isaac") or {}
    src = isaac.get("source") or {}
    keys = ([src.get("joint")] if src.get("joint") else []) + [s.get("joint") for s in isaac.get("sets", [])]
    out = {"keys": keys, "screen_prims": isaac.get("screen_prims", []), "looks": sorted(isaac.get("looks", {}))}
    for j in keys:
        prim = stage.GetPrimAtPath(j) if j else None
        if not prim or not prim.IsA(UsdPhysics.Joint):
            errors.append(f"latch key {j!r}: not a physics joint in the stage")
    for p in out["screen_prims"]:
        if not stage.GetPrimAtPath(p):
            errors.append(f"latch screen {p!r}: not in the stage")
    for state, per in (isaac.get("looks") or {}).items():
        for p, look in per.items():
            if not stage.GetPrimAtPath(look.get("material", "")):
                errors.append(f"latch look {state!r} of {p!r}: material {look.get('material')!r} not in the stage")
    attr = stage.GetPrimAtPath((isaac.get("state_attr") or "").split(".")[0] or "/")
    state = attr.GetAttribute("rss:latch:state").Get() if attr else None
    out["state_t0"] = state
    if state != d.get("initial_state"):
        errors.append(f"latch state at t=0 is {state!r}, want {d.get('initial_state')!r}")
    bound_ok = True
    for p, look in ((isaac.get("looks") or {}).get(d.get("initial_state")) or {}).items():
        prim = stage.GetPrimAtPath(p)
        got = UsdShade.MaterialBindingAPI(prim).GetDirectBinding().GetMaterialPath() if prim else None
        if str(got) != look.get("material"):
            bound_ok = False
            errors.append(f"latch screen {p!r} is bound to {got}, want the initial look {look.get('material')!r}")
    out["initial_look_bound"] = bound_ok
    return out


def _conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def _rotate(q, v):
    p = _qmul(_qmul(q, [v[0], v[1], v[2], 0.0]), _conj(q))
    return p[:3]


def score(report: dict, rigid_ok, deform_ok, anything: bool) -> dict:
    """Strict verdict, and the near-pass verdict with every tolerance times RELAX."""
    strict = rigid_ok(1.0) and deform_ok(1.0) and anything
    relaxed = rigid_ok(RELAX) and deform_ok(RELAX) and anything
    return {"rigid_ok": rigid_ok(1.0 if strict else RELAX), "deformables_ok": deform_ok(1.0 if strict else RELAX),
            "strict_ok": strict, "ok": relaxed, "tolerance": "strict" if strict else ("relaxed" if relaxed else "fail"),
            "relax_factor": RELAX}


def _one_deform_ok(d: dict, k: float) -> bool:
    """One deformable at tolerance factor k: finite throughout, sane at t=0, simulated (or pinned on purpose), no fall,
    and its end-vs-start motion under the bar. (``peak_point_motion_m``, sampled during the window, is reported only:
    on 019ff123 label inserts in their bags peaked at 0.13-0.16 m and ended 0.03 m away; not judged until reviewed.)"""
    motion = d.get("max_point_motion_m", 0.0)
    return bool(d["finite"] and d.get("start_ok", True) and (d["simulated"] or d.get("fully_pinned"))
                and d["lowest_point_drop_m"] < DEFORM_DROP_TOL_M * k and motion < DEFORM_MOTION_TOL_M * k)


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
        return all(_one_deform_ok(d, k) for d in deform)

    out = {**report, **score(report, rigid_ok, deform_ok, bool(n_b or deform))}
    if report.get("mechanisms_ok") is False:
        out.update(ok=False, strict_ok=False, tolerance="fail")
    return out


VOLUME_SIM_API = "OmniPhysicsVolumeDeformableSimAPI"
POSE_API = "OmniPhysicsDeformablePoseAPI"


def volume_bind_pose(stage, paths=None) -> dict:
    """Give each volume deformable (UsdGeom.TetMesh with OmniPhysicsVolumeDeformableSimAPI) a bind pose equal to its
    rest shape (OmniPhysicsDeformablePoseAPI, purposes ["bindPose"], points = omniphysics:restShapePoints), unless it
    already has one. Isaac 6.2 / omni.physx 110.4 embeds the rest shape in the bind pose; with none it uses the mesh's
    current points, i.e. the START shape, and rescales the rest shape uniformly by maxextent(points) / maxextent(rest)
    (fixer 7d repro, 2026-11-14: a folded wrist weight came back as its flat rest x0.549, J 0.16; a 0.8-scaled start
    kept 0.8 as its rest). With the bind pose = rest, the body keeps its own rest shape, size and mass and starts in
    the written shape (copied from isaac_doab/level1.py 38e81019, no level1 import). Rest shape, material and topology are not changed. Idempotent; paths=None: every volume body."""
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
        others = [c for c in [str(c.GetPath()) for c in body.GetChildren()] if c != str(prim.GetPath())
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
        # --gpu N is an index into the GPUs this process may already see (2026-11-06): the runner sets
        # CUDA_VISIBLE_DEVICES to the job's GPU and passes --gpu 0; overwriting it with '0' put every
        # Isaac check on physical GPU 0 (the C pilot's GPU). Only without a mask is N a physical GPU.
        _vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]
        os.environ["CUDA_VISIBLE_DEVICES"] = _vis[a.gpu] if a.gpu < len(_vis) else str(a.gpu)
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
        deformables = []
        for p in stage.Traverse():
            if "OmniPhysicsDeformableBodyAPI" not in p.GetAppliedSchemas():
                continue
            if p.GetAttribute("points"):
                deformables.append(p)
                continue
            # A hierarchical deformable (body API on an Xform): its simulation mesh is the child with a sim API.
            sim_children = [c for c in p.GetChildren() if any(a in c.GetAppliedSchemas() for a in (
                "OmniPhysicsSurfaceDeformableSimAPI", "OmniPhysicsVolumeDeformableSimAPI"))]
            deformables.extend(sim_children[:1] or [p])

        def deformable_points() -> dict:
            out = {}
            for p in deformables:
                pts = p.GetAttribute("points").Get()
                if pts is not None:
                    out[str(p.GetPath())] = [tuple(map(float, v)) for v in pts]
            return out

        deform_start = deformable_points()
        # A deformable whose points cannot be read is not silently left out (dev 2026-11-07): it fails as unreadable.
        unreadable = sorted(str(p.GetPath()) for p in deformables if str(p.GetPath()) not in deform_start)
        # Peak motion over the window (sampled every DEFORM_SAMPLE_S), reported beside the end-vs-start motion; a piece
        # that goes non-finite at any sample fails as non-finite.
        deform_peak = {k: 0.0 for k in deform_start}
        deform_peak_nonfinite = set()

        def sample_deformables():
            now = deformable_points()
            for k, p0 in deform_start.items():
                p1 = now.get(k, p0)
                if not all(math.isfinite(c) for v in p1 for c in v):
                    deform_peak_nonfinite.add(k)
                    continue
                m = max((math.dist(a, b) for a, b in zip(p0, p1)), default=0.0)
                if m > deform_peak[k]:
                    deform_peak[k] = m
        roots = [str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
        mechanisms = mechanism_static_checks(stage, manifest)
        # PhysX reports a joint that exceeded its break force/torque as a JOINT_BREAK simulation event; listened to
        # where this Isaac build offers the stream (best effort), and judged in any case by the bodies' relative pose.
        joint_breaks: list[str] = []
        _subs = []
        if mechanisms:
            try:
                from omni.physx.bindings._physx import SimulationEvent

                def _on_event(event):
                    if event.type == int(SimulationEvent.JOINT_BREAK):
                        joint_breaks.append(str(dict(event.payload)))

                _subs.append(physx.get_simulation_event_stream_v2().create_subscription_to_pop(_on_event))
            except Exception as exc:  # noqa: BLE001
                report["joint_break_events_unavailable"] = f"{type(exc).__name__}: {exc}"

        def mech_rel() -> dict:
            """Each joined-at-start mechanism's relative pose (position of b in a's frame, b's quat in a's)."""
            out = {}
            for d in manifest.get("mechanisms", []) or []:
                if (((d.get("params") or {}).get("soft") or {}).get("attachment")):
                    continue  # a deformable has no rigid pose; its points' motion is the deformables' check
                tf = []
                for b in d.get("bodies") or []:
                    got = physx.get_rigidbody_transformation(b) if b else None
                    if got and got.get("ret_val"):
                        tf.append((list(got["position"]), list(got["rotation"])))
                    else:  # a static side (the world, or a collider without RigidBodyAPI): where the stage put it
                        if b and stage.GetPrimAtPath(b):
                            from pxr import UsdGeom

                            m = UsdGeom.Xformable(stage.GetPrimAtPath(b)).ComputeLocalToWorldTransform(0)
                            t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
                            tf.append((list(t), [*q.GetImaginary(), q.GetReal()]))
                        else:
                            tf.append(([0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]))
                (pa, qa), (pb, qb) = tf
                out[d["name"]] = (_rotate(_conj(qa), [pb[i] - pa[i] for i in range(3)]), _qmul(_conj(qa), qb))
            return out

        # old bundles: no bind pose on volume TetMeshes -> PhysX rescales their rest shape to the start extent
        _vb = volume_bind_pose(stage)
        if _vb["bound"] or _vb["skipped"] or _vb["unbound_rescaled"]:
            report["volume_bind_pose"] = _vb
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
        mech_start = mech_rel() if mechanisms else {}
        want = manifest.get("body_poses_xyz_xyzw", {})
        pose_err = sorted(
            ((math.dist(start[b], want[b][:3]), b) for b in start if b in want), reverse=True
        )
        every = max(1, int(round(DEFORM_SAMPLE_S * hz)))
        for i in range(int(a.seconds * hz)):
            sim.simulate(dt, t)
            sim.fetch_results()
            t += dt
            if deform_start and (i + 1) % every == 0:
                sample_deformables()
        end = poses()
        mech_end = mech_rel() if mechanisms else {}
        deform_end = deformable_points()  # read before the tensor view below touches the simulation
        # Which deformables PhysX actually holds (tensor API): a sheet resting perfectly still moves < 1e-7 m and was
        # judged "never simulated" (Video_9eba786d, 2026-11-06). Best effort: without the API, motion decides as before.
        in_physx = None
        # only the ones that did not move need asking (a pattern PhysX does not hold logs an [Error] line)
        still = [k for k, p0 in deform_start.items()
                 if max((math.dist(u, w) for u, w in zip(p0, deform_end.get(k, p0))), default=0.0) <= 1e-7]
        if still:
            try:
                import omni.physics.tensors as _opt

                _sv = _opt.create_simulation_view("numpy", stage_id)
                in_physx = set()
                from pxr import UsdGeom as _UsdGeom

                for k in still:
                    kp = stage.GetPrimAtPath(k)
                    par = kp.GetParent()
                    # the body API sits on the mesh itself, or on its Xform parent (hierarchical deformable)
                    body = str(par.GetPath()) if par and "OmniPhysicsDeformableBodyAPI" in par.GetAppliedSchemas() else k
                    is_vol = kp.IsA(_UsdGeom.TetMesh)
                    try:
                        v = (_sv.create_volume_deformable_body_view(body) if is_vol
                             else _sv.create_surface_deformable_body_view(body))
                        if v is not None and int(v.count) > 0:
                            in_physx.add(k)
                    except Exception:  # noqa: BLE001
                        pass
                report["still_deformables_in_physx_view"] = f"{len(in_physx)}/{len(still)}"
            except Exception as exc:  # noqa: BLE001
                in_physx = None
                report["deformable_view_unavailable"] = f"{type(exc).__name__}: {exc}"
        for sub in _subs:
            try:
                sub.unsubscribe()
            except Exception:  # noqa: BLE001
                pass
        for r in mechanisms:
            p0, q0 = mech_start.get(r["name"], ([0, 0, 0], [0, 0, 0, 1]))
            p1, q1 = mech_end.get(r["name"], (p0, q0))
            moved = math.dist(p0, p1)
            dot = min(1.0, abs(sum(a * b for a, b in zip(q0, q1))))
            turned = 2.0 * math.acos(dot)
            r["rest_relative_motion_m"] = round(moved, 6)
            r["rest_relative_rotation_rad"] = round(turned, 6)
            starts_joined = bool(r["enabled_states_t0"])
            r["held_at_rest"] = (not starts_joined) or (moved < MECH_REL_TOL_M and turned < MECH_REL_TOL_RAD)
            if not r["held_at_rest"]:
                r["errors"].append(f"joined at t=0 but the parts moved {moved * 1e3:.2f} mm / {turned:.4f} rad "
                                   f"apart in {a.seconds} s at rest (broke or slipped)")
            r["ok"] = not r["errors"]
        report["mechanisms"] = mechanisms
        report["joint_break_events"] = joint_breaks
        mechanisms_ok = all(r["ok"] for r in mechanisms) and not joint_breaks
        report["mechanisms_ok"] = mechanisms_ok
        # Deformables: PhysX writes simulated points back to the stage. One that fell through its support or
        # blew up shows as a big drop of its lowest point or non-finite points; one PhysX ignored never moves.
        deform_report = []
        for path, p0 in deform_start.items():
            p1 = deform_end.get(path, p0)
            fin = all(math.isfinite(c) for v in p1 for c in v) and path not in deform_peak_nonfinite
            moved = max((math.dist(a, b) for a, b in zip(p0, p1)), default=0.0)
            peak = max(moved, deform_peak.get(path, 0.0)) if fin else float("nan")
            drop = (min(v[2] for v in p0) - min(v[2] for v in p1)) if fin and p0 else float("nan")
            # Where it starts: a piece that reaches the stage already blown up (019ff276's towel: 100+ km wide) is
            # judged on that, not only on what PhysX does with it next.
            start_fin = all(math.isfinite(c) for v in p0 for c in v)
            ext = (max(max(v[i] for v in p0) - min(v[i] for v in p0) for i in range(3)) if start_fin and p0
                   else float("nan"))
            rec = {"prim": path, "points": len(p0), "finite": fin, "max_point_motion_m": round(moved, 5),
                   "peak_point_motion_m": round(peak, 5) if math.isfinite(peak) else None,
                   "lowest_point_drop_m": round(drop, 5), "simulated": moved > 1e-7,
                   "start_extent_m": round(ext, 4) if math.isfinite(ext) else None,
                   "start_ok": start_fin and ext < DEFORM_START_EXTENT_M}
            if not rec["simulated"] and in_physx is not None and path in in_physx:
                rec["simulated"] = True  # held by PhysX and simply at rest
                rec["at_rest_in_physx"] = True
            deform_report.append(rec)
        for path in unreadable:
            deform_report.append({"prim": path, "points": 0, "finite": False, "max_point_motion_m": float("nan"),
                                  "peak_point_motion_m": None, "lowest_point_drop_m": float("nan"), "simulated": False,
                                  "start_ok": False, "error": "points not readable"})
        report["deformables"] = deform_report
        pinned = set(manifest.get("fully_pinned_deformables", []))
        for d in deform_report:
            d["fully_pinned"] = d["prim"] in pinned  # held in place on purpose: not moving is right

        def _deform_ok(k):
            return all(_one_deform_ok(d, k) for d in deform_report)
        finite = all(all(math.isfinite(v) for v in p) for p in end.values())
        rope = set(manifest.get("rope_bodies", []))
        # A seal's strips (/Mechanisms/<seal>/top_k, bottom_k) are attached to the bag's lips: they move with the bag,
        # which is judged as a deformable (finite, simulated, no fall). Judging them as rigid bodies at rest failed
        # open bags that settle a few cm (2026-11-05: 4 of 6 seal failures). A closed seal's hold is judged by its
        # mechanism check (the strips' relative motion). Their drift is still reported, apart.
        seal_scopes = {"/root/Mechanisms/" + str(d.get("name")) + "/" for d in (manifest.get("mechanisms") or [])
                       if d.get("type") == "seal"}
        strips = {b for b in end if any(b.startswith(sc) for sc in seal_scopes)}
        drift = sorted(((math.dist(end[b], start[b]), b) for b in end if b in start and b not in rope and b not in strips),
                       reverse=True)
        report["seal_strip_drift"] = sorted(((round(math.dist(end[b], start[b]), 5), b) for b in strips if b in start),
                                            reverse=True)[:20]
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

        report["deform_motion_tol_m"] = DEFORM_MOTION_TOL_M
        report.update(score(report, _rigid_ok, _deform_ok, bool(bodies or deform_report)))
        if not mechanisms_ok:
            # A mechanism that is mis-enabled, too weak to hold its own part, or broke at rest fails the gate
            # outright: no relaxed tier for it.
            report.update(ok=False, strict_ok=False, tolerance="fail")
    except Exception as exc:  # noqa: BLE001 - the report is the product
        report.update(ok=False, error=f"{type(exc).__name__}: {exc}")
    try:  # what this check actually ran on (2026-11-06): traceable across Isaac / PhysX versions
        import importlib.metadata as _md
        import omni.kit.app as _kit
        _app = _kit.get_app(); _em = _app.get_extension_manager()
        def _ext(n):
            try:
                return (_em.get_extension_dict(_em.get_enabled_extension_id(n)) or {}).get("package", {}).get("version")
            except Exception:  # noqa: BLE001
                return None
        report["versions"] = {"isaacsim": _md.version("isaacsim"), "kit": _app.get_build_version(),
                              "omni.physx": _ext("omni.physx"), "manifest_solver": manifest.get("solver"),
                              "gpu": a.gpu is not None if hasattr(a, "gpu") else None}
    except Exception as exc:  # noqa: BLE001
        report["versions"] = {"error": f"{type(exc).__name__}: {exc}"}
    (out_dir / "isaac_check.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    app.close()
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
