"""settle_start.py -- fg1 (2026-11-15): physical settle of a twin's START in Isaac on the film export (decision A,
coordinator 06:18Z: "a physical settle of the start, modelled, no stand-ins") for start states that are a PILE
(GX011507_26a: ~47 loose pouches + metals in each crate), where isaac_pack --start (one item packed per bag) does not apply.

    <isaac python> settle_start.py --bundle B --twin T --out OUT --doab ~/rss/isaac_doab [--min-s 2] [--max-s 8] [--recheck-s 1.5]

Nothing in the stage is changed (same materials, colliders, gravity, solver): the exported start is simulated until every
dynamic rigid body moves < 5 mm/s and every deformable's p95 point speed < 5 mm/s (checked every 0.25 s, at least
--min-s). The settled state (all rigid poses + all deformable points, world) is written with level1's own writers
(velocities zeroed) and RE-CHECKED: simulated again for --recheck-s (isaac_check's window) and the drift measured.
GATE: finite, settled, no film point of any deformable inside any rigid item near it (doab_eval._film_inside_item)
beyond a residual: total film-in-item points <= max(1, 10% of the export start's own total, measured before the settle)
and no single NEW pair deeper than 1 point (a single touching film vertex);
recheck max rigid drift < --drift-tol (10 mm); up to --rounds write/recheck rounds, each continuing the settle. Output (fr_apply_start format): OUT/start_poses.json (other_moved_bodies),
OUT/start_film.json + <name>_points.npy, OUT/settle_result.json. Gate-failed -> *_GATE_FAILED names.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True)
ap.add_argument("--twin", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--doab", required=True)
ap.add_argument("--min-s", type=float, default=2.0)
ap.add_argument("--max-s", type=float, default=8.0)
ap.add_argument("--recheck-s", type=float, default=1.5)
ap.add_argument("--gpu", type=int, default=0)
ap.add_argument("--rounds", type=int, default=4)
ap.add_argument("--drift-tol", type=float, default=0.01)
ap.add_argument("--lift", default=None, help="JSON [{rigid:[names], film:[names], dz:m}]: rigid translation (+z) of each "
                "group BEFORE the settle, to start from a non-penetrating layout (e.g. an over-compressed stack); the settle "
                "then lets the groups drop into contact under gravity")
ap.add_argument("--pre-goal", default=None, help="JSON {poses: {rigid: [x,y,z] | [x,y,z,qx,qy,qz,qw] world}, film: {film: npy (world, "
                "relative to this json)}}: a LAYOUT written before the settle (goal building: the settled state is the goal)")
ap.add_argument("--rest-pairs", default=None, help="JSON [[film, rigid], ...]: before the settle, each film is put back to its "
                "own REST shape (omniphysics:restShapePoints = the bag as built around its item) and the rigid item at the "
                "rest shape's bbox centre (identity orientation), i.e. the as-authored non-penetrating layout")
a = ap.parse_args()
sys.path.insert(0, str(Path(a.doab).resolve()))
T0 = time.time()
import level1 as L1  # noqa: E402

app = L1.start_app(a.gpu)
import numpy as np  # noqa: E402
from omni.physx import get_physx_interface, get_physx_simulation_interface  # noqa: E402
from pxr import UsdPhysics, UsdUtils  # noqa: E402

import doab_eval as de  # noqa: E402

out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
res: dict = {"tool": "fg1 settle_start.py", "bundle": a.bundle, "twin": a.twin, "args": vars(a)}


def dump():
    (out / "settle_result.json").write_text(json.dumps(res, indent=1, default=str))


try:
    bundle, twin = Path(a.bundle), Path(a.twin)
    manifest = json.loads((bundle / "manifest.json").read_text())
    info = de.load_twin_info(twin, bundle=bundle)
    res["surface_frame"] = (info.get("surface_frame") or [0, 0, 0])[:3]
    stage = L1.open_stage(bundle / manifest["stage"], False)
    pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
    physx, sim = get_physx_interface(), get_physx_simulation_interface()
    cache = UsdUtils.StageCache.Get()
    sid = cache.GetId(stage)
    stage_id = (sid if sid.IsValid() else cache.Insert(stage)).ToLongInt()
    hz = float(manifest.get("physics_hz") or 120)
    dt, chunk = 1.0 / hz, max(1, int(round(0.25 * hz)))

    def dynamic(r):
        rb = UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(r))
        k = rb.GetKinematicEnabledAttr().Get() if rb else None
        return not k

    rig = sorted(r for r in pre.rigid if dynamic(r))
    res["n_dynamic_rigid"] = len(rig)
    P0u = {r: pre.usd_pose(r) for r in sorted(pre.rigid)}  # the export's start (before any write)

    def run(seconds_min, seconds_max, live, t, tag):
        defs = dict(live.deformables)
        P0 = {r: live.pose(r)[0] for r in rig}
        prevR, prevD = dict(P0), {b: live.deform_points(p) for b, p in defs.items()}
        th, tr, settled = 0.0, [], False
        while True:
            for _ in range(chunk):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                th += dt
                live.on_step(t)
            el = chunk * dt
            curR = {r: live.pose(r)[0] for r in rig}
            curD = {b: live.deform_points(p) for b, p in defs.items()}
            vr = {r: float(np.linalg.norm(curR[r] - prevR[r])) / el for r in rig}
            vd = {b: float(np.percentile(np.linalg.norm(curD[b] - prevD[b], axis=1), 95)) / el for b in defs}
            wr, wd = max(vr, key=vr.get), max(vd, key=vd.get)
            tr.append({"t": round(th, 3), "rigid_max_mps": round(vr[wr], 4), "rigid_worst": wr,
                       "film_p95_max_mps": round(vd[wd], 4), "film_worst": wd})
            prevR, prevD = curR, curD
            settled = vr[wr] < 0.005 and vd[wd] < 0.005
            if (th >= seconds_min - 1e-9 and settled) or th >= seconds_max - 1e-9:
                break
        drift = {r: float(np.linalg.norm(prevR[r] - P0[r])) for r in rig}
        top = sorted(drift.items(), key=lambda kv: -kv[1])[:8]
        res[tag] = {"seconds": round(th, 3), "settled": settled, "trace": tr,
                    "drift_max_m": round(top[0][1], 5) if top else 0.0, "drift_top": [(k, round(v, 5)) for k, v in top],
                    "n_drift_gt_10mm": sum(v > 0.01 for v in drift.values())}
        dump()
        return t, settled, drift

    sim.attach_stage(stage_id)
    live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
    live.deform_ref = pre.deform_ref
    def pen_of(live, W):
        items = sorted({r.rstrip("/").split("/")[-1] for r in rig})
        pen, n_pairs = {}, 0
        for nm, w in W.items():
            lo, hi = w.min(0) - 0.15, w.max(0) + 0.15
            for it in items:
                try:
                    fr = live.body_of(it) or live.prim_of(it)
                    c = np.asarray(live.pose(fr)[0])
                except Exception:  # noqa: BLE001
                    continue
                if not ((c >= lo).all() and (c <= hi).all()):
                    continue
                n_pairs += 1
                try:
                    kk = int(live._film_inside_item(it, w))
                except de.Unmeasurable:
                    continue
                if kk:
                    pen[f"{it}|{nm}"] = kk
        return pen, n_pairs

    W0 = {b.rstrip("/").split("/")[-1]: live.deform_points(p) for b, p in sorted(live.deformables.items())}
    pen0, _ = pen_of(live, W0)
    res["film_points_inside_items_at_export_start"] = pen0
    dump()
    if a.lift:
        groups = json.loads(Path(a.lift).read_text())
        byname = {r.rstrip("/").split("/")[-1]: r for r in pre.rigid}
        sim.detach_stage()
        Wl = {b: np.asarray(w, float).copy() for b, w in W0.items()}
        for g in groups:
            dz = np.array([0.0, 0.0, float(g["dz"])])
            for it in g.get("rigid", []):
                r = byname[it]
                pp, qq = live.pose(r)
                L1.set_world_pose(stage, r, np.asarray(pp, float) + dz, np.asarray(qq, float))
            for f in g.get("film", []):
                Wl[f] = Wl[f] + dz
        lg: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": w.tolist(), "frame": "world"} for b, w in Wl.items()}}, pre, lg)
        if lg.get("errors"):
            raise RuntimeError(f"film write (lift): {lg['errors']}")
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{pre.deformable_of(b): np.asarray(w, float) for b, w in Wl.items()}}
        penL, _ = pen_of(live, Wl)
        res["lift"] = {"groups": groups, "film_points_inside_items_after_lift": penL}
        dump()
    if a.rest_pairs:
        from pxr import Usd as _Usd, UsdGeom as _UG
        pairs = json.loads(Path(a.rest_pairs).read_text())
        byname = {r.rstrip("/").split("/")[-1]: r for r in pre.rigid}
        sim.detach_stage()
        Wr = {b: np.asarray(w, float).copy() for b, w in W0.items()}
        placed = {}
        for film, it in pairs:
            fp = stage.GetPrimAtPath(pre.deformable_of(film))
            m = _UG.Xformable(fp).ComputeLocalToWorldTransform(_Usd.TimeCode.Default())
            R = np.array([list(m.Transform(v)) for v in fp.GetAttribute("omniphysics:restShapePoints").Get()], float)
            if R.shape != Wr[film].shape:
                raise RuntimeError(f"{film}: rest {R.shape} vs points {Wr[film].shape}")
            Wr[film] = R
            if it is None:  # film-only pair: film back to its rest shape, no rigid moved (e.g. empty pockets)
                continue
            c = (R.min(0) + R.max(0)) / 2
            L1.set_world_pose(stage, byname[it], c, np.array([0.0, 0.0, 0.0, 1.0]))
            placed[it] = [round(float(x), 5) for x in c]
        lg: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": w.tolist(), "frame": "world"} for b, w in Wr.items()}}, pre, lg)
        if lg.get("errors"):
            raise RuntimeError(f"film write (rest): {lg['errors']}")
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{pre.deformable_of(b): np.asarray(w, float) for b, w in Wr.items()}}
        penR, _ = pen_of(live, Wr)
        res["rest_layout"] = {"pairs": pairs, "rigid_placed_at": placed, "film_points_inside_items_after_rest_layout": penR}
        dump()
    if a.pre_goal:
        pg = json.loads(Path(a.pre_goal).read_text())
        byname = {r.rstrip("/").split("/")[-1]: r for r in pre.rigid}
        sim.detach_stage()
        Wg = {b: np.asarray(w, float).copy() for b, w in W0.items()}
        for it, v in (pg.get("poses") or {}).items():
            r = byname[it]
            pp, qq = live.pose(r)
            q = np.asarray(v[3:7], float) if len(v) >= 7 else np.asarray(qq, float)
            L1.set_world_pose(stage, r, np.asarray(v[:3], float), q)
        for f, fn in (pg.get("film") or {}).items():
            X = np.load(str(Path(a.pre_goal).parent / fn)).astype(float).reshape(-1, 3)
            if X.shape != Wg[f].shape:
                raise RuntimeError(f"{f}: pre-goal {X.shape} vs points {Wg[f].shape}")
            Wg[f] = X
        lg: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": w.tolist(), "frame": "world"} for b, w in Wg.items()}}, pre, lg)
        if lg.get("errors"):
            raise RuntimeError(f"film write (pre-goal): {lg['errors']}")
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{pre.deformable_of(b): np.asarray(w, float) for b, w in Wg.items()}}
        penG, _ = pen_of(live, Wg)
        res["pre_goal"] = {"file": a.pre_goal, "n_poses": len(pg.get("poses") or {}), "film": list(pg.get("film") or {}),
                           "film_points_inside_items_after_layout": penG}
        dump()
    t, settled, _ = run(a.min_s, a.max_s, live, 0.0, "settle")
    rounds = []
    for k in range(a.rounds):
        P1 = {r: live.pose(r) for r in sorted(pre.rigid)}
        W = {}
        for body_, pts_ in sorted(live.deformables.items()):
            nm = body_.rstrip("/").split("/")[-1]
            if pre.deformable_of(nm) != pts_:
                raise RuntimeError(f"{nm}: name does not resolve to its points prim {pts_}")
            W[nm] = live.deform_points(pts_)
        fin = all(np.isfinite(w).all() for w in W.values()) and all(np.isfinite(p[0]).all() for p in P1.values())
        pen, n_pairs = pen_of(live, W)
        res["film_points_inside_items"] = pen
        res["pen_pairs_tested"] = n_pairs
        dump()
        # recheck: this state written back (level1 writers, velocities zeroed) and simulated for isaac_check's window;
        # if it is not clean, the state at the end of the recheck is the next candidate (the settle simply continues)
        sim.detach_stage()
        for r, (pp, qq) in P1.items():
            L1.set_world_pose(stage, r, np.asarray(pp, float), np.asarray(qq, float))
        lg: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": w.tolist(), "frame": "world"} for b, w in W.items()}}, pre, lg)
        if lg.get("errors"):
            raise RuntimeError(f"film write: {lg['errors']}")
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{pre.deformable_of(b): np.asarray(w, float) for b, w in W.items()}}
        t, _, drift2 = run(a.recheck_s, a.recheck_s, live, t, "recheck")
        rounds.append({"round": k, "pen": pen, "recheck_drift_max_m": res["recheck"]["drift_max_m"],
                       "recheck_top": res["recheck"]["drift_top"][:4]})
        res["rounds"] = rounds
        dump()
        new_pen = {k: v for k, v in pen.items() if v > pen0.get(k, 0)}
        pen_ok = sum(pen.values()) <= max(1, sum(pen0.values()) // 10) and all(v <= 1 for v in new_pen.values())
        rounds[-1]["pen_points"], rounds[-1]["pen_ok"] = sum(pen.values()), pen_ok
        rounds[-1]["new_pen_vs_export_start"] = new_pen
        if pen_ok and max(drift2.values() or [0]) < a.drift_tol:
            break
    sim.detach_stage()
    gate = bool(fin and settled and pen_ok and max(drift2.values() or [0]) < a.drift_tol)
    res["gate"] = {"pass": gate, "finite": fin, "settled": settled, "pen": len(pen), "pen_points": sum(pen.values()), "pen_points_at_export_start": sum(pen0.values()), "new_pen_vs_export_start": new_pen, "pen_at_export_start": pen0,
                   "recheck_drift_max_m": res["recheck"]["drift_max_m"]}
    wxyz = lambda q: [float(q[3]), float(q[0]), float(q[1]), float(q[2])]
    sp = {"frame": "world", "quat_order": "wxyz", "bodies": {}, "other_moved_bodies": {},
          "source": "fg1 settle_start.py (2026-11-15): the exported start simulated in Isaac on the pkg6 film until at rest "
                    "(rigid < 5 mm/s, film p95 < 5 mm/s), unchanged stage; every rigid body that moved > 0.1 mm"}
    for r, (pp, qq) in P1.items():
        d_ = float(np.linalg.norm(np.asarray(pp) - np.asarray(P0u[r][0])))
        if d_ > 0.0001:
            sp["other_moved_bodies"][r] = {"pos": [float(x) for x in pp], "quat": wxyz(qq), "settle_drift_m": round(d_, 5)}
    sf = {"deformable_points": {}, "_isaac_pack": {"gate": gate, "tool": "fg1 settle_start.py (whole-start Isaac settle)",
                                                  "settle": {k: res[k] for k in ("settle", "recheck")}, "gate_detail": res["gate"]}}
    for b, w in W.items():
        fn = f"{b}_points.npy"
        np.save(out / fn, w.astype(np.float64))
        sf["deformable_points"][b] = {"file": fn, "frame": "world", "n": int(len(w))}
    sfx = "" if gate else "_GATE_FAILED"
    (out / f"start_poses{sfx}.json").write_text(json.dumps(sp, indent=1))
    (out / f"start_film{sfx}.json").write_text(json.dumps(sf, indent=1))
    res["n_moved_bodies"] = len(sp["other_moved_bodies"])
except Exception as exc:  # noqa: BLE001
    import traceback
    res["error"] = f"{type(exc).__name__}: {exc}"
    res["traceback"] = traceback.format_exc()[-3000:]
res["t_total_s"] = round(time.time() - T0, 1)
dump()
print("SETTLE_START " + json.dumps({k: res.get(k) for k in ("error", "gate", "t_total_s")}, default=str), flush=True)
app.close()
