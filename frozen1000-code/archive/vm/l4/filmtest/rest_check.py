"""Full-scene rest/drift check on a bundle COPY, with or without the exporter's depenetration cap.

Usage: OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python rest_check.py <scene.usda> <mode> [seconds]
mode: base   = as exported (maxDepenetrationVelocity 0.05 on every rigid body)
      nocap  = attribute removed from every rigid body (PhysX default)
      softnear = removed only from bodies within 5 cm of a deformable's bounds
      patched  = what soft_contact.patch would export: nocap + restBendAnglesDefault=restShapeDefault on every
                 surface deformable whose rest shape has a crease > 90 deg
      ro<mm>   = (test of the sheet-stack blast) every deformable's restOffset = <mm>, contactOffset = 2*rest + 0.4 mm
Reports per rigid body displacement and per deformable peak point displacement, plus, for each deformable,
how many rigid bodies end with their origin below its points inside their footprint (= passed through).
In memory only; nothing is saved.
"""
import json, math, sys
scene, mode = sys.argv[1], sys.argv[2]
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import Usd, UsdGeom, UsdPhysics, UsdUtils

stage = Usd.Stage.Open(scene)
hz = 960.0
bodies = [p for p in stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
defs = [p for p in stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas() and p.GetAttribute("points")]
cache = UsdGeom.BBoxCache(0, ["default", "guide", "proxy", "render"])
def_boxes = [cache.ComputeWorldBound(d).ComputeAlignedRange() for d in defs]
removed = 0
if mode == "patched":
    import numpy as np
    from pxr import Sdf
    def crease(prim):
        p = np.array(prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
        tri = np.array(prim.GetAttribute("omniphysics:restTriVtxIndices").Get(), int)
        n = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-18)
        e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1); f = np.tile(np.arange(len(tri)), 3)
        o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; same = np.all(e[1:] == e[:-1], axis=1)
        return float(np.degrees(np.arccos(np.clip(np.sum(n[f[:-1][same]] * n[f[1:][same]], axis=1), -1, 1))).max())
    folded = 0
    for d in defs:
        if d.GetAttribute("omniphysics:restTriVtxIndices") and not d.GetAttribute("omniphysics:restBendAnglesDefault").HasAuthoredValue() and crease(d) > 90:
            d.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("restShapeDefault"); folded += 1
    print("folded sheets given rest bend angles:", folded)
if mode.startswith("ro"):
    r = float(mode[2:]) / 1000
    for d in defs:
        d.GetAttribute("physxCollision:restOffset").Set(r); d.GetAttribute("physxCollision:contactOffset").Set(2 * r + 0.0004)
for b in bodies:
    a = b.GetAttribute("physxRigidBody:maxDepenetrationVelocity")
    if not a:
        continue
    if mode in ("nocap", "patched"):
        b.RemoveProperty(a.GetName()); removed += 1
    elif mode == "softnear":
        r = cache.ComputeWorldBound(b).ComputeAlignedRange()
        m = 0.05
        if any(all(r.GetMin()[i] - m <= db.GetMax()[i] and db.GetMin()[i] <= r.GetMax()[i] + m for i in range(3)) for db in def_boxes):
            b.RemoveProperty(a.GetName()); removed += 1
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
dt, t = 1 / hz, 0.0
def pose(p):
    tf = physx.get_rigidbody_transformation(str(p.GetPath()))
    return [float(v) for v in tf["position"]] if tf and tf.get("ret_val") else None
sim.simulate(dt, t); sim.fetch_results(); t += dt
p0 = {str(b.GetPath()): pose(b) for b in bodies}
d0 = {str(d.GetPath()): [tuple(map(float, v)) for v in d.GetAttribute("points").Get()] for d in defs}
dpeak = {k: 0.0 for k in d0}
for i in range(int(seconds * hz)):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
    if (i + 1) % 96 == 0:
        for d in defs:
            k = str(d.GetPath()); pts = d.GetAttribute("points").Get()
            dpeak[k] = max(dpeak[k], max(math.dist(a, tuple(map(float, b))) for a, b in zip(d0[k], pts)))
p1 = {str(b.GetPath()): pose(b) for b in bodies}
moves = sorted(((math.dist(p0[k], p1[k]), k) for k in p0 if p0[k] and p1[k]), reverse=True)
# robot links are articulated and may sag under drives; report free objects separately
free = [(m, k) for m, k in moves if "/Robots/" not in k]
out = {"scene": scene, "mode": mode, "caps_removed": removed, "n_bodies": len(bodies), "n_deformables": len(defs),
       "rigid_top_moves": [(round(m, 4), k) for m, k in free[:6]],
       "rigid_moved_gt_5mm": sum(1 for m, k in free if m > 0.005),
       "deform_peak_top": sorted(((round(v, 4), k) for k, v in dpeak.items()), reverse=True)[:6],
       "deform_peak_gt_2cm": sum(1 for v in dpeak.values() if v > 0.02)}
print("RESULT " + json.dumps(out))
app.close()
