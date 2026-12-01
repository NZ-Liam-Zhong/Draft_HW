"""Direct bagging test on an exported bundle (copy): does a rigid item stay in/on the bag's film for 2 s?

  ~/rss/isaac/bin/python bag_test.py --bundle B --twin T --pairs item:bag[,item:bag...] --mode goal|drop|start
                                     [--goal goal.json] --out result.json [--seconds 2]
mode start: the scene as exported (items that start in a bag); goal: the scene's L1 goal.json applied (as level1.py);
drop: each item placed level, centred over its bag, its bottom 2 cm above the bag's top film, released.
inside: each item placed level between the bag's two layers at the bag's centre (bottom 1 mm over the lower layer)
        when the layers there are apart by more than the item's height + 2 mm; else the pair is reported "closed".
inflate / inflate_rest (the rest shape lifted too): the bag's TOP layer (its points above the bag's mid-plane) is lifted in a smooth bump over the item's
        footprint by the item's height + 4 mm in the stage's initial state (rest shape untouched), the item put level
        between the layers at the bag centre 1 mm above the bottom layer, all released: does the closing bag keep
        the item between its layers (as a mouth held open and the item slid in would leave it)?
Per pair, every 0.1 s: item bottom z (world bound of its colliders), the film points of the bag under the item's
footprint (min / max z) and the bag's xy bounds. Verdict at the end:
  in_or_on  : some film under the item at or below its bottom, item centre inside the bag's xy bounds (an item
              on film rests restOffset ~0.4-0.5 mm above it; one that went through has every film point above it)
  through   : film under the item but all of it above the item's bottom (item went under/through the film)
  film_rise_m: how far the film under the item rose above its start top (a sheet springing open, > 2 cm flagged)
  off_bag   : no film under the item's footprint / centre outside the bag's xy bounds
Placed items carry their attached deformables (all points) and jointed bodies along (res["carried"]).
Uses ~/rss/isaac_doab (doab_eval, level1.apply_goal) read-only.
"""
import argparse, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "rss/isaac_doab"))
ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--twin", required=True)
ap.add_argument("--pairs", required=True); ap.add_argument("--mode", default="drop")
ap.add_argument("--goal"); ap.add_argument("--out", required=True); ap.add_argument("--seconds", type=float, default=2.0)
a = ap.parse_args()
bundle, twin = Path(a.bundle).resolve(), Path(a.twin).resolve()
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
res = {"bundle": str(bundle), "mode": a.mode, "pairs": {}}
try:
    import numpy as np
    from omni.physx import get_physx_interface, get_physx_simulation_interface
    from pxr import Gf, Usd, UsdGeom, UsdUtils
    import doab_eval as de
    import level1
    manifest = json.loads((bundle / "manifest.json").read_text())
    info = de.load_twin_info(twin, bundle=bundle)
    stage = Usd.Stage.Open(str(bundle / manifest["stage"]))
    pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
    if a.mode == "goal":
        res["goal_applied"] = str(level1.apply_goal(stage, manifest, json.loads(Path(a.goal).read_text()), pre))[:300]
    purposes = [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide, UsdGeom.Tokens.proxy, UsdGeom.Tokens.render]
    pairs = []
    for pr in a.pairs.split(","):
        item, bag = pr.split(":")
        body, pts = pre.body_of(item), pre.deformable_of(bag)
        if not body or not pts:
            res["pairs"][pr] = {"error": f"body={body} bag_points={pts}"}; continue
        pairs.append((pr, item, bag, body, pts))
    def bag_pts(p):
        return pre.deform_points(p)
    def colliders(body):
        from pxr import UsdPhysics
        out = [p for p in Usd.PrimRange(stage.GetPrimAtPath(body)) if p.HasAPI(UsdPhysics.CollisionAPI)]
        return out or [stage.GetPrimAtPath(body)]
    def bound(body):
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), purposes)
        r = Gf.Range3d()
        for c in colliders(body):
            r.UnionWith(cache.ComputeWorldBound(c).ComputeAlignedRange())
        return np.array(r.GetMin()), np.array(r.GetMax())
    # world transforms before any placement: a placed item carries what is bonded/jointed to it (carry_companions)
    M0 = {body: UsdGeom.Xformable(stage.GetPrimAtPath(body)).ComputeLocalToWorldTransform(0) for pr, item, bag, body, pts in pairs}
    if a.mode == "drop":
        for pr, item, bag, body, pts in pairs:
            P = bag_pts(pts); c = P.mean(0)
            q = Gf.Quatd(1, 0, 0, 0)
            p0, _ = pre.usd_pose(body)
            lo, hi = bound(body)
            # level it, then put its collider bottom 2 cm above the film top, centred on the bag's points
            level1.set_world_pose(stage, body, [c[0], c[1], 0.0], [0, 0, 0, 1])
            lo, hi = bound(body)
            ctr = 0.5 * (lo + hi)
            cur = np.array(UsdGeom.Xformable(stage.GetPrimAtPath(body)).ComputeLocalToWorldTransform(0).ExtractTranslation())
            level1.set_world_pose(stage, body, [cur[0] + c[0] - ctr[0], cur[1] + c[1] - ctr[1], cur[2] + P[:, 2].max() + 0.02 - lo[2]], [0, 0, 0, 1])
    if a.mode in ("inflate", "inflate_rest"):
        for pr, item, bag, body, pts in pairs:
            prim = stage.GetPrimAtPath(pts)
            loc = np.asarray(prim.GetAttribute("points").Get(), float)
            P = bag_pts(pts)
            mtx = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)).T  # local->world (column)
            c = np.median(P, axis=0)
            level1.set_world_pose(stage, body, [c[0], c[1], 2.0], [0, 0, 0, 1])
            lo, hi = bound(body); h = hi[2] - lo[2]
            hx, hy = 0.5 * (hi[0] - lo[0]), 0.5 * (hi[1] - lo[1])
            zmid = 0.5 * (np.percentile(P[:, 2], 5) + np.percentile(P[:, 2], 95))
            top = P[:, 2] > zmid
            dx = np.clip(1 - (np.abs(P[:, 0] - c[0]) - hx - 0.005) / 0.02, 0, 1)
            dy = np.clip(1 - (np.abs(P[:, 1] - c[1]) - hy - 0.005) / 0.02, 0, 1)
            lift = (h + 0.004) * dx * dy * top
            Wn = P.copy(); Wn[:, 2] += lift
            inv = np.linalg.inv(mtx)
            newloc = (np.c_[Wn, np.ones(len(Wn))] @ inv.T)[:, :3]
            prim.GetAttribute("points").Set([Gf.Vec3f(*map(float, v)) for v in newloc])
            if a.mode == "inflate_rest":  # the REST shape gets the same open pocket (an export with a rest gap)
                ra = prim.GetAttribute("omniphysics:restShapePoints")
                R = np.asarray(ra.Get(), float)
                if len(R) == len(newloc):
                    Rw = (np.c_[R, np.ones(len(R))] @ mtx.T)[:, :3]
                    Rw[:, 2] += lift
                    ra.Set([Gf.Vec3f(*map(float, v)) for v in (np.c_[Rw, np.ones(len(Rw))] @ inv.T)[:, :3]])
            bottom_z = float(np.percentile(P[(~top) & (dx * dy > 0.5), 2], 50)) if ((~top) & (dx * dy > 0.5)).any() else float(P[:, 2].min())
            ctr = 0.5 * (lo + hi)
            cur = np.array(UsdGeom.Xformable(stage.GetPrimAtPath(body)).ComputeLocalToWorldTransform(0).ExtractTranslation())
            level1.set_world_pose(stage, body, [cur[0] + c[0] - ctr[0], cur[1] + c[1] - ctr[1], cur[2] + bottom_z + 0.001 - lo[2]], [0, 0, 0, 1])
            res["pairs"][pr] = {"lifted_points": int((lift > 0).sum()), "item_height_m": round(float(h), 4),
                                "bottom_layer_z": round(bottom_z, 5)}
    if a.mode == "inside":
        keep = []
        for pr, item, bag, body, pts in pairs:
            P = bag_pts(pts); c = P.mean(0)
            p0, q0 = pre.usd_pose(body)
            level1.set_world_pose(stage, body, [c[0], c[1], 2.0], [0, 0, 0, 1])
            lo, hi = bound(body); h = hi[2] - lo[2]
            hx, hy = 0.5 * (hi[0] - lo[0]), 0.5 * (hi[1] - lo[1])
            m = (abs(P[:, 0] - c[0]) < max(hx, 0.01)) & (abs(P[:, 1] - c[1]) < max(hy, 0.01))
            z = np.sort(P[m, 2])
            gap, low = 0.0, None
            if len(z) > 1:
                d = np.diff(z); j = int(d.argmax()); gap, low = float(d[j]), float(z[j])
            res["pairs"][pr] = {"layer_gap_m": round(gap, 4), "item_height_m": round(float(h), 4)}
            if low is None or gap < h + 0.002:
                res["pairs"][pr]["verdict"] = "closed"
                level1.set_world_pose(stage, body, list(p0), list(q0))  # back where it was exported
                continue
            ctr = 0.5 * (lo + hi)
            cur = np.array(UsdGeom.Xformable(stage.GetPrimAtPath(body)).ComputeLocalToWorldTransform(0).ExtractTranslation())
            level1.set_world_pose(stage, body, [cur[0] + c[0] - ctr[0], cur[1] + c[1] - ctr[1], cur[2] + low + 0.001 - lo[2]], [0, 0, 0, 1])
            keep.append((pr, item, bag, body, pts))
        pairs = keep
    def carry_companions():
        """A placed item takes along (same rigid motion) the deformables attached to it (all their points, so a
        partly bonded label/flap is not left behind and stretched across the scene) and the bodies jointed to it."""
        from pxr import UsdPhysics
        moved = {b for b in M0 if not Gf.IsClose(M0[b], UsdGeom.Xformable(stage.GetPrimAtPath(b)).ComputeLocalToWorldTransform(0), 1e-9)}
        out = {}
        for b in moved:
            D = M0[b].GetInverse() * UsdGeom.Xformable(stage.GetPrimAtPath(b)).ComputeLocalToWorldTransform(0)  # p_w' = p_w * D
            under = lambda t: str(t) == b or str(t).startswith(b + "/")
            defs, bods = set(), set()
            for q in stage.Traverse():
                if "Attachment" in q.GetTypeName():
                    ts = {r.GetName(): [str(x) for x in r.GetTargets()] for r in q.GetRelationships()}
                    s0, s1 = ts.get("omniphysics:src0", []), ts.get("omniphysics:src1", [])
                    if any(under(x) for x in s1): defs.update(s0)
                    if any(under(x) for x in s0): defs.update(s1)
                elif q.IsA(UsdPhysics.Joint):
                    j = UsdPhysics.Joint(q); b0 = [str(x) for x in j.GetBody0Rel().GetTargets()]; b1 = [str(x) for x in j.GetBody1Rel().GetTargets()]
                    if any(under(x) for x in b0): bods.update(b1)
                    if any(under(x) for x in b1): bods.update(b0)
            for d in sorted(defs):
                prim = stage.GetPrimAtPath(d); at = prim.GetAttribute("points") if prim else None
                if not at or not at.Get() or d in M0: continue
                L = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
                K = np.array(L * D * L.GetInverse())  # row-vector local -> local
                P = np.asarray(at.Get(), float); P = (np.c_[P, np.ones(len(P))] @ K)[:, :3]
                at.Set([Gf.Vec3f(*map(float, v)) for v in P]); out.setdefault(b, []).append(d)
            for o in sorted(bods):
                prim = stage.GetPrimAtPath(o)
                if not prim or o in M0 or not prim.HasAPI(UsdPhysics.RigidBodyAPI): continue
                W = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0) * D
                qq = W.RemoveScaleShear().ExtractRotationQuat(); tt = W.ExtractTranslation()
                level1.set_world_pose(stage, o, list(tt), [*qq.GetImaginary(), qq.GetReal()]); out.setdefault(b, []).append(o)
        return out
    if a.mode != "goal":
        res["carried"] = carry_companions()
    physx, sim = get_physx_interface(), get_physx_simulation_interface()
    cache = UsdUtils.StageCache.Get(); sid = cache.GetId(stage)
    sim.attach_stage((sid if sid.IsValid() else cache.Insert(stage)).ToLongInt())
    hz = float(manifest.get("physics_hz") or 120); dt, t = 1.0 / hz, 0.0
    # local collider bound in the body frame, so the live pose gives the live bottom
    local = {}
    for pr, item, bag, body, pts in pairs:
        lo, hi = bound(body)
        m = UsdGeom.Xformable(stage.GetPrimAtPath(body)).ComputeLocalToWorldTransform(0)
        inv = m.GetInverse()
        corners = [Gf.Vec3d(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        local[pr] = [np.array(inv.Transform(c)) for c in corners]
    def measure(pr, body, pts):
        tf = physx.get_rigidbody_transformation(body)
        if not tf or not tf.get("ret_val"):
            return None
        p = np.array(tf["position"], float); qx, qy, qz, qw = tf["rotation"]
        R = np.array(Gf.Matrix3d(Gf.Quatd(qw, Gf.Vec3d(qx, qy, qz))).GetTranspose())
        cs = np.array([R @ c + p for c in local[pr]])
        lo, hi = cs.min(0), cs.max(0)
        P = bag_pts(pts)
        m = (P[:, 0] > lo[0]) & (P[:, 0] < hi[0]) & (P[:, 1] > lo[1]) & (P[:, 1] < hi[1])
        u = P[m, 2]
        bl, bh = P.min(0), P.max(0)
        ctr = 0.5 * (lo + hi)
        inside_xy = bool(bl[0] <= ctr[0] <= bh[0] and bl[1] <= ctr[1] <= bh[1])
        return {"t": round(t, 2), "item_bottom": round(float(lo[2]), 5), "item_center": [round(float(v), 4) for v in ctr],
                "film_under_n": int(m.sum()), "film_under_min": round(float(u.min()), 5) if len(u) else None,
                "film_under_max": round(float(u.max()), 5) if len(u) else None, "inside_bag_xy": inside_xy,
                "finite": bool(np.isfinite(P).all() and np.isfinite(p).all())}
    traces = {pr: [] for pr, *_ in pairs}
    film_top0 = {pr: float(bag_pts(pts)[:, 2].max()) for pr, item, bag, body, pts in pairs}
    n = int(math.ceil(a.seconds * hz)); every = max(1, int(round(0.1 * hz)))
    for i in range(n + 1):
        if i % every == 0 or i == n:
            for pr, item, bag, body, pts in pairs:
                traces[pr].append(measure(pr, body, pts))
        sim.simulate(dt, t); sim.fetch_results(); t += dt
    for pr, item, bag, body, pts in pairs:
        tr = [x for x in traces[pr] if x]
        e = tr[-1] if tr else None
        if e is None:
            v = "no_pose"
        elif not e["finite"]:
            v = "non_finite"
        elif e["film_under_n"] == 0 or not e["inside_bag_xy"]:
            v = "off_bag"
        elif e["film_under_min"] <= e["item_bottom"]:
            v = "in_or_on"
        else:
            v = "through"
        sink = (tr[0]["item_bottom"] - e["item_bottom"]) if tr and e else None
        res["pairs"].setdefault(pr, {}); res["pairs"][pr].update({"item_body": body, "bag_points": pts, "verdict": v, "end": e,
                            "start": tr[0] if tr else None,
                            "film_rise_m": round(max((x["film_under_max"] or 0) for x in tr) - film_top0[pr], 4) if tr else None, "drop_m": round(sink, 4) if sink is not None else None,
                            "trace_bottom": [x["item_bottom"] for x in tr][::2],
                            "trace_film_min": [x["film_under_min"] for x in tr][::2]})
except Exception as exc:  # noqa: BLE001
    import traceback
    res["error"] = f"{type(exc).__name__}: {exc}"; res["tb"] = traceback.format_exc()[-1500:]
Path(a.out).write_text(json.dumps(res, indent=1))
print("BAGTEST", json.dumps({k: (v.get("verdict") if isinstance(v, dict) else v) for k, v in res["pairs"].items()}), res.get("error", ""))
app.close()
