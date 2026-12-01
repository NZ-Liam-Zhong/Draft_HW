# l2op UNSURE triage, SCENE-only variants (coordinator 2026-11-18T21:20Z). Pre-attach hook exec'd by level2_bag.py
# --pre-attach with stage/manifest/log, BEFORE attach_stage. Authored on the SESSION layer (strongest; the scene file is
# never edited). Env: MACT_SCENE_VARIANT = break_x<K> | filter | neighbour_away ; MACT_ONLY = mechanism names (required).
#   break_x<K>      every PhysX joint between the mechanism's own bodies: breakForce / breakTorque x K
#   filter          contact filtered (FilteredPairsAPI) between the mechanism's bodies and every collider within 5 mm
#                   of them that is not one of its own bodies (static env included)
#   neighbour_away  every DYNAMIC body within 5 mm of the mechanism (not its own) made kinematic + collision off
#   iters_x<K>      the mechanism's own rigid bodies: PhysX solver position/velocity iteration counts x K (from the
#                   authored value, else the PhysX defaults 4/1; cap 255) -> does a weld that drifts before breakTorque stiffen?
# Writes log["triage_scene"] = {variant, mechs, joints/filtered/moved lists}.
import os as _os
from pxr import Usd, UsdGeom, UsdPhysics, Sdf, Gf

_V = _os.environ.get("MACT_SCENE_VARIANT", "")
_ONLY = [s for s in _os.environ.get("MACT_ONLY", "").split(",") if s]
_rep = {"variant": _V, "mechs": _ONLY}
log["triage_scene"] = _rep
_old = stage.GetEditTarget()
stage.SetEditTarget(Usd.EditTarget(stage.GetSessionLayer()))
try:
    _mb = set()
    for _d in manifest.get("mechanisms") or []:
        if _d.get("name") in _ONLY:
            _mb.update(_d.get("bodies") or [])
            for _pt in ((_d.get("params") or {}).get("points") or []):
                _mb.update(_pt.get("bodies") or [])
    _mb = {b for b in _mb if b}
    _rep["bodies"] = sorted(_mb)

    def _owner(p):
        q = p
        while q and q.GetPath() != Sdf.Path.absoluteRootPath:
            if q.HasAPI(UsdPhysics.RigidBodyAPI):
                return q
            q = q.GetParent()
        return None

    def _mine(p):
        s = str(p.GetPath())
        return any(s == b or s.startswith(b + "/") for b in _mb)

    if _V.startswith("break_x"):
        _k = float(_V[len("break_x"):])
        _js = []
        for p in stage.Traverse():
            if not p.IsA(UsdPhysics.Joint):
                continue
            j = UsdPhysics.Joint(p)
            t0 = [str(x) for x in j.GetBody0Rel().GetTargets()]
            t1 = [str(x) for x in j.GetBody1Rel().GetTargets()]
            if not (t0 and t1 and t0[0] in _mb and t1[0] in _mb):
                continue
            e = {"joint": str(p.GetPath())}
            for nm, at in (("force", j.GetBreakForceAttr()), ("torque", j.GetBreakTorqueAttr())):
                v = at.Get() if at else None
                if v is not None and abs(v) < 1e30:
                    at.Set(float(v) * _k)
                    e[nm] = [float(v), float(v) * _k]
            _js.append(e)
        _rep["joints"] = _js
        _rep["note"] = "no PhysX joint between the mechanism bodies" if not _js else None
    elif _V.startswith("iters_x"):
        from pxr import PhysxSchema
        _k = int(float(_V[len("iters_x"):]))
        _bs = []
        for b in sorted(_mb):
            o = stage.GetPrimAtPath(b)
            if not (o and o.HasAPI(UsdPhysics.RigidBodyAPI)):
                continue
            pa = PhysxSchema.PhysxRigidBodyAPI.Apply(o)
            e = {"body": b}
            for nm, get, mk, dflt in (("pos", pa.GetSolverPositionIterationCountAttr, pa.CreateSolverPositionIterationCountAttr, 4),
                                      ("vel", pa.GetSolverVelocityIterationCountAttr, pa.CreateSolverVelocityIterationCountAttr, 1)):
                at = get()
                v = at.Get() if at and at.HasAuthoredValue() else None
                v0 = int(v) if v else dflt
                mk(min(255, v0 * _k))
                e[nm] = [v0, min(255, v0 * _k)]
            _bs.append(e)
        _rep["iters"] = _bs
        _rep["note"] = "no rigid body among the mechanism bodies" if not _bs else None
    elif _V in ("filter", "neighbour_away"):
        _bc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.proxy, UsdGeom.Tokens.guide, UsdGeom.Tokens.render])
        def _box(p):
            r = _bc.ComputeWorldBound(p).ComputeAlignedRange()
            return None if r.IsEmpty() else (r.GetMin(), r.GetMax())
        _cols = [p for p in stage.Traverse() if p.HasAPI(UsdPhysics.CollisionAPI)]
        _mine_boxes = [b for b in (_box(p) for p in _cols if _mine(p)) if b]
        if not _mine_boxes:
            _mine_boxes = [b for b in (_box(stage.GetPrimAtPath(x)) for x in _mb if stage.GetPrimAtPath(x)) if b]
        def _near(b, tol=0.005):
            for lo, hi in _mine_boxes:
                if all(b[0][i] <= hi[i] + tol and b[1][i] >= lo[i] - tol for i in range(3)):
                    return True
            return False
        _nb = {}
        for p in _cols:
            if _mine(p):
                continue
            b = _box(p)
            if b and _near(b):
                o = _owner(p)
                _nb.setdefault(str(o.GetPath()) if o else str(p.GetPath()), []).append(p)
        if _V == "filter":
            _done = []
            for b in sorted(_mb):
                bp = stage.GetPrimAtPath(b)
                if not bp:
                    continue
                fp = UsdPhysics.FilteredPairsAPI.Apply(bp)
                rel = fp.CreateFilteredPairsRel()
                for k in sorted(_nb):
                    rel.AddTarget(Sdf.Path(k))
                _done.append(b)
            _rep["filtered"] = {"bodies": _done, "against": sorted(_nb)}
        else:
            _mv = []
            for k, cs in sorted(_nb.items()):
                o = stage.GetPrimAtPath(k)
                if not o.HasAPI(UsdPhysics.RigidBodyAPI):
                    continue   # static env stays (that is the filter variant)
                rb = UsdPhysics.RigidBodyAPI(o)
                if rb.GetKinematicEnabledAttr().Get():
                    continue
                rb.CreateKinematicEnabledAttr(True)
                for c in Usd.PrimRange(o):
                    if c.HasAPI(UsdPhysics.CollisionAPI):
                        UsdPhysics.CollisionAPI(c).CreateCollisionEnabledAttr(False)
                _mv.append(k)
            _rep["moved"] = _mv
            _rep["static_near"] = [k for k in sorted(_nb) if k not in _mv]
    elif _V == "clip":
        # clip (seal DECISION A 2026-11-19T21:45Z): NO physics change. A camera /World/Doab/mact_clip framed on the
        # mechanism's bodies (after --start-state: goal poses), mostly from above (seal strips lie on the film); level2
        # records it with --record --camera mact_clip (mech_actuate.py --record-camera).
        _bbc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render, UsdGeom.Tokens.proxy])
        _rg = Gf.Range3d()
        for _b in sorted(_mb):
            _p = stage.GetPrimAtPath(_b)
            if _p:
                _rg.UnionWith(_bbc.ComputeWorldBound(_p).ComputeAlignedRange())
        if _rg.IsEmpty():
            _rep["error"] = "clip: no mechanism body bounds"
        else:
            _c = _rg.GetMidpoint(); _span = max(_rg.GetSize().GetLength(), 0.08)
            _dir = Gf.Vec3d(-0.4, -0.4, 1.0).GetNormalized()
            _eye = _c + _dir * (1.6 * _span)
            _cam = UsdGeom.Camera.Define(stage, "/World/Doab/mact_clip")
            _cam.CreateFocalLengthAttr(18.0); _cam.CreateClippingRangeAttr(Gf.Vec2f(0.005, 100))
            _m = Gf.Matrix4d().SetLookAt(_eye, _c, Gf.Vec3d(0, 0, 1)).GetInverse()
            UsdGeom.Xformable(_cam).AddTransformOp().Set(_m)
            _rep["camera"] = {"path": "/World/Doab/mact_clip", "target": [round(x, 4) for x in _c], "eye": [round(x, 4) for x in _eye],
                              "span_m": round(_span, 4)}
    elif _V:
        _rep["error"] = f"unknown variant {_V}"
finally:
    stage.SetEditTarget(_old)
print("[triage_pre]", _rep, flush=True)
