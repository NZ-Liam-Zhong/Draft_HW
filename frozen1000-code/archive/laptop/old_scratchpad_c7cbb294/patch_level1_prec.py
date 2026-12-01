"""Idempotent patch of isaac_doab/level1.py (2026-11-12, fix VM): set_world_pose keeps the authored precision of
xformOp:translate / :orient / :scale when it re-creates the ops (a package authoring quatd orient failed with
'typeName quatd does not match the requested precision PrecisionFloat'). Writes <file>.new then mv (atomic)."""
import os, sys
from pathlib import Path
p = Path(sys.argv[1]); s = p.read_text()
if "_authored_precision" in s:
    print("already patched", p); sys.exit(0)
old = """        xf.ClearXformOpOrder()
        ops = {T: xf.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble), O: xf.AddOrientOp(UsdGeom.XformOp.PrecisionFloat)}
        if sval is not None:
            xf.AddScaleOp(UsdGeom.XformOp.PrecisionFloat).Set(sval)"""
new = """        xf.ClearXformOpOrder()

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
            xf.AddScaleOp(_authored_precision("xformOp:scale", UsdGeom.XformOp.PrecisionFloat)).Set(sval)"""
if s.count(old) != 1:
    print("PATTERN NOT FOUND", p); sys.exit(2)
s = s.replace(old, new)
compile(s, str(p), "exec")
tmp = p.with_suffix(".py.new"); tmp.write_text(s); os.replace(tmp, p); print("patched", p)
