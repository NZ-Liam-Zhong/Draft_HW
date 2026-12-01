# diag_fric.py: friction / material of $DIAG_OBJS (comma list) and of the gripper pads; deformable type.
import json as _json, os as _os
from pxr import Usd, UsdShade
out = {}
def mat_info(prim):
    res = {}
    for p in Usd.PrimRange(prim):
        b = UsdShade.MaterialBindingAPI(p)
        for purpose in ("physics", ""):
            try:
                m = b.ComputeBoundMaterial(purpose)[0] if purpose else b.ComputeBoundMaterial()[0]
            except Exception:  # noqa: BLE001
                m = None
            if m:
                mp = m.GetPrim()
                res[str(mp.GetPath())] = {a.GetName(): a.Get() for a in mp.GetAttributes()
                                          if "riction" in a.GetName() or "restitution" in a.GetName() or "Stiffness" in a.GetName() or "youngs" in a.GetName().lower() or "thickness" in a.GetName().lower()}
        apis = [str(x) for x in p.GetAppliedSchemas()]
        if any("Deformable" in x for x in apis):
            res.setdefault("_deformable_prims", []).append([str(p.GetPath()), apis])
        if len(res) > 8:
            break
    return res
for n in [x for x in _os.environ.get("DIAG_OBJS", "").split(",") if x]:
    prim = world._stage.GetPrimAtPath(world.paths.get(n, n))  # noqa: F821
    out[n] = mat_info(prim) if prim else "no prim"
pads = [p for p in world._stage.Traverse() if str(p.GetPath()).startswith("/World/Doab") and "finger" in p.GetName().lower()][:2]  # noqa: F821
out["pads"] = {str(p.GetPath()): mat_info(p) for p in pads}
log("DIAGFRIC " + _json.dumps(out, default=str))  # noqa: F821
