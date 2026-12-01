# diag_cols.py: collider prims of body $DIAG_BODYPATH: type, bound relative to the body, approximation.
import json as _json, os as _os
from pxr import Usd, UsdGeom, UsdPhysics
bp = world._stage.GetPrimAtPath(_os.environ["DIAG_BODYPATH"])  # noqa: F821
cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
out = {"body": str(bp.GetPath()), "local_extent": world.local_extent(str(bp.GetPath())), "cols": []}  # noqa: F821
for p in Usd.PrimRange(bp):
    if p.HasAPI(UsdPhysics.CollisionAPI):
        r = cache.ComputeRelativeBound(p, bp).ComputeAlignedRange()
        a = p.GetAttribute("physics:approximation")
        out["cols"].append({"path": str(p.GetPath()), "type": p.GetTypeName(), "lo": [round(x, 4) for x in r.GetMin()],
                            "hi": [round(x, 4) for x in r.GetMax()], "approx": a.Get() if a else None,
                            "n_pts": len(UsdGeom.Mesh(p).GetPointsAttr().Get() or []) if p.IsA(UsdGeom.Mesh) else None})
log("DIAGCOLS " + _json.dumps(out, default=str))  # noqa: F821
