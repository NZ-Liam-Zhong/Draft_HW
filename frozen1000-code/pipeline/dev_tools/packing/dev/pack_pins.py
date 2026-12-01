# IN-SIM PACKING pre-attach hook (pack tool, 2026-11-29; from l2op bag_pins.py 1ccf279a, extended to several bags).
# exec'd by level2 --pre-attach with stage/glayer/log; edit target = the anonymous gripper layer (scene never edited).
# Per bag of the plan: KINEMATIC pins (no collider) at the centroids of the two mouth lips and of the sealed end, each
# tied to its film vertices with an OmniPhysicsVtxXformAttachment (the exporter's own attachment type for seal strips).
# Packing apparatus only: every attachment is disabled before the packed state is saved. Env PACK_PLAN = plan.json.
import json as _json, os as _os
import numpy as _np
from pxr import Gf, Sdf, UsdGeom, UsdPhysics, Vt

_plan = _json.loads(open(_os.environ["PACK_PLAN"]).read())
_made = {}
for _bi, _spec in enumerate(_plan["bags"]):
    _bag = stage.GetPrimAtPath(_spec["bag_prim"])
    _m = UsdGeom.Xformable(_bag).ComputeLocalToWorldTransform(0)
    _M = _np.array([[_m[i][j] for j in range(4)] for i in range(4)])
    _W = _np.asarray(_bag.GetAttribute("points").Get(), float) @ _M[:3, :3] + _M[3, :3]
    for _lip in [k for k in ("top", "bottom", "body") if k in _spec["lips"] and _spec["lips"][k]["vtx"]]:
        _idx = _spec["lips"][_lip]["vtx"]
        _c = _W[_idx].mean(0)
        _pp = f"/World/Doab/PackPin_{_bi}_{_lip}"
        _xf = UsdGeom.Xform.Define(stage, _pp)
        _xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*map(float, _c)))
        _xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(1, 0, 0, 0))
        _rb = UsdPhysics.RigidBodyAPI.Apply(_xf.GetPrim())
        _rb.CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(_xf.GetPrim()).CreateMassAttr(0.01)
        _at = stage.DefinePrim(f"{_pp}/attachment", "OmniPhysicsVtxXformAttachment")
        _at.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool, custom=True).Set(True)
        _at.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray, custom=True).Set(Vt.IntArray(list(map(int, _idx))))
        _loc = [Gf.Vec3f(*map(float, _W[i] - _c)) for i in _idx]
        _at.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray, custom=True).Set(Vt.Vec3fArray(_loc))
        _at.CreateRelationship("omniphysics:src0", custom=True).SetTargets([Sdf.Path(_spec["bag_prim"])])
        _at.CreateRelationship("omniphysics:src1", custom=True).SetTargets([Sdf.Path(_pp)])
        _made[f"{_spec['bag']}:{_lip}"] = {"pin": _pp, "n_vtx": len(_idx), "at": [round(float(x), 5) for x in _c]}
    # TRAY: a kinematic 2 mm plate (collider) the size of the bag's footprint, parked far below the scene. The routine
    # brings it up under the bag once the pins have lifted it, so the film is supported from below while it is packed
    # and carried (a hand under the bag): small parts sink through an unsupported film in PhysX.
    _n = _np.array(_spec["n"], float); _d = _np.array(_spec["inward"], float); _a = _np.cross(_n, _d); _a /= _np.linalg.norm(_a)
    _d = _np.cross(_a, _n)
    _rel = _W - _W.mean(0)
    _ed, _ea, _en = _rel @ _d, _rel @ _a, _rel @ _n
    _ctr = _W.mean(0) + _d * (_ed.max() + _ed.min()) / 2 + _a * (_ea.max() + _ea.min()) / 2 + _n * (_en.min() - 0.0015 - 0.001)
    _half = [float((_ed.max() - _ed.min()) / 2 + 0.005), float((_ea.max() - _ea.min()) / 2 + 0.005), 0.001]
    _Rm = _np.array([_d, _a, _n]).T                       # columns = tray x, y, z axes in the world
    from scipy.spatial.transform import Rotation as _Rot
    _q = _Rot.from_matrix(_Rm).as_quat()
    _tp = f"/World/Doab/PackTray_{_bi}"
    _tx = UsdGeom.Xform.Define(stage, _tp)
    _tx.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(float(_ctr[0]), float(_ctr[1]), float(_ctr[2]) - 5.0))
    _tx.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(float(_q[3]), Gf.Vec3d(float(_q[0]), float(_q[1]), float(_q[2]))))
    UsdPhysics.RigidBodyAPI.Apply(_tx.GetPrim()).CreateKinematicEnabledAttr(True)
    _cb = UsdGeom.Cube.Define(stage, _tp + "/plate")
    _cb.CreateSizeAttr(1.0)
    _cb.AddScaleOp().Set(Gf.Vec3f(2 * _half[0], 2 * _half[1], 2 * _half[2]))
    UsdPhysics.CollisionAPI.Apply(_cb.GetPrim())
    UsdGeom.Imageable(_cb.GetPrim()).CreatePurposeAttr("guide")
    _made[f"{_spec['bag']}:tray"] = {"prim": _tp, "home": [float(x) for x in _ctr], "half": _half, "q": [float(x) for x in _q]}
    # soft pack items (film cards, sleeves): ONE pin tied to every vertex, so the item is carried as it lies
    for _ii, _it in enumerate(_spec["items"]):
        if _it.get("kind") != "soft" or not _it.get("cloth"):
            continue
        _sp = stage.GetPrimAtPath(_it["prim"])
        _m = UsdGeom.Xformable(_sp).ComputeLocalToWorldTransform(0)
        _M = _np.array([[_m[i][j] for j in range(4)] for i in range(4)])
        _W = _np.asarray(_sp.GetAttribute("points").Get(), float) @ _M[:3, :3] + _M[3, :3]
        _idx = list(range(len(_W))); _c = _W.mean(0)
        _pp = f"/World/Doab/PackSoft_{_bi}_{_ii}"
        _xf = UsdGeom.Xform.Define(stage, _pp)
        _xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*map(float, _c)))
        _xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(1, 0, 0, 0))
        UsdPhysics.RigidBodyAPI.Apply(_xf.GetPrim()).CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(_xf.GetPrim()).CreateMassAttr(0.01)
        _at = stage.DefinePrim(f"{_pp}/attachment", "OmniPhysicsVtxXformAttachment")
        _at.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool, custom=True).Set(True)    # holds the item where it lies until its turn
        _at.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray, custom=True).Set(Vt.IntArray(_idx))
        _at.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray, custom=True).Set(
            Vt.Vec3fArray([Gf.Vec3f(*map(float, _W[i] - _c)) for i in _idx]))
        _at.CreateRelationship("omniphysics:src0", custom=True).SetTargets([Sdf.Path(_it["prim"])])
        _at.CreateRelationship("omniphysics:src1", custom=True).SetTargets([Sdf.Path(_pp)])
        _made[f"{_spec['bag']}:soft:{_it['name']}"] = {"pin": _pp, "n_vtx": len(_idx)}
log["pack_pins"] = _made
open(_os.environ["PACK_PLAN"] + ".pins.json", "w").write(_json.dumps(_made))
print("[pack_pins]", _json.dumps(_made), flush=True)
