# l2op bag spike pre-attach hook (exec'd by level2_bag.py --pre-attach with stage/glayer/log; edit target = gripper layer).
# Two KINEMATIC pins (no collider) at the centroids of the two mouth lips, each tied to its lip's film vertices with an
# OmniPhysicsVtxXformAttachment (the exporter's own attachment type for seal strips). Test apparatus only: the scene
# file is never edited; pins live in the anonymous gripper layer. Env BAG_SPEC = spec.json from bag_spec.py.
import json as _json, os as _os
import numpy as _np
from pxr import Gf, Sdf, UsdGeom, UsdPhysics, Vt

_spec = _json.loads(open(_os.environ["BAG_SPEC"]).read())
_bag = stage.GetPrimAtPath(_spec["bag_prim"])
_m = UsdGeom.Xformable(_bag).ComputeLocalToWorldTransform(0)
_M = _np.array([[_m[i][j] for j in range(4)] for i in range(4)])
_W = _np.asarray(_bag.GetAttribute("points").Get(), float) @ _M[:3, :3] + _M[3, :3]
_made = {}
for _lip in [k for k in ("top", "bottom", "body") if k in _spec["lips"] and _spec["lips"][k]["vtx"]]:  # v2.8: + body (sealed end held in place)
    _idx = _spec["lips"][_lip]["vtx"]
    _c = _W[_idx].mean(0)
    _pp = f"/World/Doab/BagPin_{_lip}"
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
    _made[_lip] = {"pin": _pp, "n_vtx": len(_idx), "at": [round(float(x), 5) for x in _c]}
log["bag_pins"] = _made
print("[bag_pins]", _json.dumps(_made), flush=True)
