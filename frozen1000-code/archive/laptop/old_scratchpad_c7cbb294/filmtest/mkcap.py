"""Make a cap variant of a patched export: every rigid body gets physxRigidBody:maxDepenetrationVelocity = V (the
patched exporter removed it in film stages). Usage: python.real mkcap.py <patched export dir> <V m/s> <out dir> [near_m]
With near_m: the cap is V (the exporter's 0.05) everywhere EXCEPT bodies within near_m of a deformable's bounds,
which stay uncapped (the "uncap near film only" variant)."""
import os, shutil, sys
from pathlib import Path
from pxr import Sdf, Usd, UsdGeom
src, v, out = Path(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3])
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
for f in src.iterdir():
    if f.is_dir():
        (out / f.name).symlink_to(f.resolve())  # textures: shared, read-only
    elif f.name == "manifest.json":
        shutil.copy2(f, out / f.name)  # copied, never linked: the checks write next to it (isaac_check.json)
layer = Sdf.Layer.FindOrOpen(str(src / "scene.usda"))
stage = Usd.Stage.Open(layer)
near_m = float(sys.argv[4]) if len(sys.argv) > 4 else None
def applied(p):
    ops = p.GetMetadata("apiSchemas")
    return set(ops.explicitItems) | set(ops.prependedItems) | set(ops.appendedItems) if ops else set()
cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "guide", "proxy", "render"])
soft = [cache.ComputeWorldBound(p).ComputeAlignedRange() for p in stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in applied(p)]
def near(p):
    r = cache.ComputeWorldBound(p).ComputeAlignedRange()
    return any(all(r.GetMin()[i] - near_m <= b.GetMax()[i] and b.GetMin()[i] <= r.GetMax()[i] + near_m for i in range(3))
               for b in soft if not b.IsEmpty())
n = 0; skipped = 0
for p in stage.Traverse():
    ops = p.GetMetadata("apiSchemas")
    names = set(ops.explicitItems) | set(ops.prependedItems) | set(ops.appendedItems) if ops else set()
    if "PhysicsRigidBodyAPI" not in names:
        continue
    if near_m is not None and near(p):
        skipped += 1
        continue
    p.AddAppliedSchema("PhysxRigidBodyAPI")
    a = p.GetAttribute("physxRigidBody:maxDepenetrationVelocity") or p.CreateAttribute(
        "physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float)
    a.Set(v); n += 1
layer.Export(str(out / "scene.usda"))
print(f"{out}: cap {v} on {n} bodies, {skipped} near film left uncapped")
