#!/usr/bin/env python3
"""apply_start.py <bundle dir> <start_pack dir>: write an Isaac-packed start state into an exported bundle (in place on a
copy): deformable film points (world -> prim local; restShapePoints untouched), rigid body world poses (translate +
orient, parent frame removed), velocities zeroed, manifest body_poses_xyz_xyzw updated. GX011440 option 2 (fixer 1d/1f)."""
import json, sys
from pathlib import Path
import numpy as np
from pxr import Gf, Usd, UsdGeom, Vt
B, P = Path(sys.argv[1]), Path(sys.argv[2])
man = json.loads((B / "manifest.json").read_text())
st = Usd.Stage.Open(str(B / man.get("stage", "scene.usda")))
cache = UsdGeom.XformCache()
log = {}
# film
bag = st.GetPrimAtPath("/root/Deformables/plastic_bag")
pw = np.load(P / "plastic_bag_points.npy").astype(np.float64)
old = np.array(bag.GetAttribute("points").Get(), dtype=np.float64)
assert pw.shape == old.shape, (pw.shape, old.shape)
inv = cache.GetLocalToWorldTransform(bag).GetInverse()
loc = np.array([inv.Transform(Gf.Vec3d(*p)) for p in pw])
bag.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(loc.astype(np.float32)))
for a in ("velocities", "physxDeformable:simulationVelocities", "omniphysics:velocities"):
    at = bag.GetAttribute(a)
    if at and at.Get() is not None: at.Set(Vt.Vec3fArray.FromNumpy(np.zeros_like(loc, dtype=np.float32)))
log["film_points_moved_max_m"] = float(np.abs(loc - old).max())
# bodies
sp = json.loads((P / "start_poses.json").read_text())
assert sp.get("quat_order", "wxyz") == "wxyz"
bodies = dict(sp.get("bodies") or {}); bodies.update(sp.get("other_moved_bodies") or {})
moved = {}
for name, b in bodies.items():
    path = b.get("path") or (name if name.startswith("/") else f"/root/Objects/{name}"); name = path.rsplit("/", 1)[-1]
    pr = st.GetPrimAtPath(path); assert pr, path
    w, x, y, z = b["quat"]
    world = Gf.Matrix4d().SetRotate(Gf.Quatd(w, Gf.Vec3d(x, y, z))) * Gf.Matrix4d().SetTranslate(Gf.Vec3d(*b["pos"]))
    local = world * cache.GetParentToWorldTransform(pr).GetInverse()
    t = local.ExtractTranslation(); q = local.ExtractRotationQuat()
    t0 = pr.GetAttribute("xformOp:translate").Get()
    pr.GetAttribute("xformOp:translate").Set(Gf.Vec3d(t))
    pr.GetAttribute("xformOp:orient").Set(Gf.Quatf(q.GetReal(), Gf.Vec3f(q.GetImaginary())))
    for a in ("physics:velocity", "physics:angularVelocity"):
        at = pr.GetAttribute(a)
        if at and at.Get() is not None: at.Set(Gf.Vec3f(0, 0, 0))
    moved[name] = round(float((Gf.Vec3d(t) - Gf.Vec3d(t0)).GetLength()), 5)
    qi = q.GetImaginary()
    man["body_poses_xyz_xyzw"][path] = [*b["pos"], qi[0], qi[1], qi[2], q.GetReal()]
st.GetRootLayer().Save()
log["bodies_moved_m"] = moved
man.setdefault("notes", [])
if isinstance(man["notes"], list):
    man["notes"].append("start state: Isaac-packed (isaac_pack START, fixer 1d/1f, 2026-11-13): 12 bag_brackets in plastic_bag; film points + body poses written over the Newton-settled export; restShapePoints unchanged")
(B / "manifest.json").write_text(json.dumps(man, indent=1))
print(json.dumps(log))
