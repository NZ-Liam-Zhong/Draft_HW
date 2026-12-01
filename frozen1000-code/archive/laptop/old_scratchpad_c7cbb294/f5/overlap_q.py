"""overlap_q.py --bundle B --task T --info I --out OUT : t=0 PhysX overlap audit (fixer2c). (1) scene-query overlap_shape of every
collider against the scene -> touching/overlapping collider pairs (incl. static/kinematic pairs, which never generate contacts);
(2) one 1/240 s step with contact reports on every rigid body -> min separation per dynamic pair (negative = penetration).
Pairs are classed dynamic / non-dynamic. passed = no dynamic pair penetrating > 2 mm."""
import argparse, json, sys
from pathlib import Path
ap = argparse.ArgumentParser()
for k in ("--bundle", "--task", "--info", "--out"): ap.add_argument(k, required=True)
ap.add_argument("--doab", default=str(Path.home() / "rss/isaac_doab")); ap.add_argument("--tol", type=float, default=0.002)
a = ap.parse_args(); sys.path.insert(0, a.doab)
import level1 as L1
app = L1.start_app(None)
import hashlib
from pxr import UsdUtils, UsdPhysics, UsdGeom, PhysxSchema, PhysicsSchemaTools, Usd
from omni.physx import get_physx_simulation_interface, get_physx_scene_query_interface
import doab_eval as de
bundle = Path(a.bundle).resolve()
manifest, _c, info = de.eval_package(bundle, Path(a.task).resolve(), Path(a.info).resolve())
stage = L1.open_stage(bundle / manifest["stage"], False)
def body_of(p):
    q = p
    while q and q.IsValid() and not q.IsPseudoRoot():
        if q.HasAPI(UsdPhysics.RigidBodyAPI): return q
        q = q.GetParent()
    return None
def dyn(b):
    if b is None: return False
    en = UsdPhysics.RigidBodyAPI(b).GetRigidBodyEnabledAttr().Get(); kin = UsdPhysics.RigidBodyAPI(b).GetKinematicEnabledAttr().Get()
    return (en is not False) and not kin
cols, bodies = [], set()
for p in Usd.PrimRange(stage.GetPseudoRoot(), Usd.TraverseInstanceProxies()):
    if p.HasAPI(UsdPhysics.CollisionAPI) and p.IsA(UsdGeom.Gprim):
        en = UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Get()
        if en is not False: cols.append(p)
    if p.HasAPI(UsdPhysics.RigidBodyAPI) and not p.IsInstanceProxy():
        bodies.add(str(p.GetPath())); r = PhysxSchema.PhysxContactReportAPI.Apply(p); r.CreateThresholdAttr().Set(0.0)
sim = get_physx_simulation_interface(); sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
sq = get_physx_scene_query_interface()
owner = lambda s: str(body_of(stage.GetPrimAtPath(s)).GetPath()) if body_of(stage.GetPrimAtPath(s)) else s
pairs = {}
for c in cols:
    b0 = body_of(c); k0 = str(b0.GetPath()) if b0 else str(c.GetPath())
    hits = []
    def cb(h): hits.append(str(h.collision)); return True
    try:
        p0, p1 = PhysicsSchemaTools.encodeSdfPath(c.GetPath()); sq.overlap_shape(p0, p1, cb, False)
    except Exception as e:
        pairs.setdefault("_errors", []).append(f"{c.GetPath()}: {e}"); continue
    for h in hits:
        k1 = owner(h)
        if k1 == k0: continue
        key = " | ".join(sorted([k0, k1])); d = dyn(stage.GetPrimAtPath(k0)) or dyn(stage.GetPrimAtPath(k1))
        pairs.setdefault(key, {"dynamic": d, "colliders": []})["colliders"].append([str(c.GetPath()), h]) if len(pairs.get(key, {}).get("colliders", [])) < 4 else None
errs = pairs.pop("_errors", [])
sim.simulate(1 / 240, 0); sim.fetch_results()
hdr, data = sim.get_contact_report()
sep = {}
idx = 0
for h in hdr:
    a0 = str(PhysicsSchemaTools.intToSdfPath(h.actor0)); a1 = str(PhysicsSchemaTools.intToSdfPath(h.actor1))
    key = " | ".join(sorted([a0, a1])); m = min([data[i].separation for i in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data)] or [1.0])
    sep[key] = min(sep.get(key, 1.0), m)
for k, v in sep.items():
    if k in pairs: pairs[k]["min_separation_m"] = round(v, 5)
    else: pairs[k] = {"dynamic": True, "colliders": [], "min_separation_m": round(v, 5), "contact_only": True}
bad = {k: v for k, v in pairs.items() if v.get("min_separation_m", 0.0) < -a.tol}
nd = {k: v for k, v in pairs.items() if not v["dynamic"]}
out = {"method": "overlap_q (fixer2c): PhysX overlap_shape per collider + 1-step contact-report separation", "tol_m": a.tol,
       "scene_sha256": hashlib.sha256((bundle / manifest["stage"]).read_bytes()).hexdigest(), "n_colliders": len(cols),
       "n_pairs_touching_or_overlapping": len(pairs), "dynamic_penetrating_pairs": bad, "non_dynamic_pairs": list(nd)[:60],
       "n_non_dynamic_pairs": len(nd), "query_errors": errs[:20], "passed": not bad, "pairs": pairs}
Path(a.out).write_text(json.dumps(out, indent=1)); print("OVQ", out["passed"], len(cols), len(pairs), len(bad), len(nd), len(errs)); app.close()
