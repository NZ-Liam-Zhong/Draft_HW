"""Graft the physical rods of a new export into an old export (bisect: old stage + capsule chains only).
usage: graft.py <old_dir> <new_dir> <out_dir>   (out_dir: a copy of old_dir, written in place)"""
import json
import sys

from pxr import Sdf, Usd

old, new, out = sys.argv[1:4]
src = Sdf.Layer.FindOrOpen(f"{new}/scene.usda")
dst = Sdf.Layer.FindOrOpen(f"{out}/scene.usda")
need = ["/root/Rods"]
stage = Usd.Stage.Open(src)
for p in Usd.PrimRange(stage.GetPrimAtPath("/root/Rods")):
    for rel in p.GetRelationships():
        for t in rel.GetTargets():
            ts = str(t.GetPrimPath())
            if not ts.startswith("/root/Rods") and not dst.GetPrimAtPath(ts):
                need.append(ts)
need = sorted(set(need))
for path in need:
    parent = Sdf.Path(path).GetParentPath()
    Sdf.CreatePrimInLayer(dst, parent)
    if not Sdf.CopySpec(src, path, dst, path):
        print("copy failed", path)
# PhysicsScene GPU capacities, if any
for name in src.GetPrimAtPath("/root/PhysicsScene").properties.keys():
    if "gpu" in name and "Capacity" in name or "gpuMax" in name:
        Sdf.CopySpec(src, f"/root/PhysicsScene.{name}", dst, f"/root/PhysicsScene.{name}")
dst.Save()
m_old = json.load(open(f"{out}/manifest.json"))
m_new = json.load(open(f"{new}/manifest.json"))
m_old["rope_bodies"] = sorted(set(m_old.get("rope_bodies", [])) | set(m_new.get("rope_bodies", [])))
for b in m_new.get("rope_bodies", []):
    m_old.setdefault("body_poses_xyz_xyzw", {})[b] = m_new["body_poses_xyz_xyzw"][b]
json.dump(m_old, open(f"{out}/manifest.json", "w"), indent=1)
print("grafted", need)
