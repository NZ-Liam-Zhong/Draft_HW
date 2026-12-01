"""fx7c: copy an Isaac bundle and edit its stage for a parameter experiment (dev only, never a deliverable).
usage: python vary.py IN_DIR OUT_DIR '{"film": "bag_", "ro": 5e-4, "co": 2e-3, "iters": 64, "hz": 1000,
        "mat": {"youngsModulus": .., "poissonsRatio": .., "surfaceBendStiffness": .., "surfaceThickness": ..},
        "rest": "restShapeDefault"|"flat", "body": "ring_", "body_co": 3e-3, "body_ro": 0, "body_ccd": true}'"""
import json, re, shutil, sys
from pathlib import Path
from pxr import Sdf, Usd, UsdPhysics
def schemas(p):
    lo = p.GetMetadata("apiSchemas")
    return set(lo.GetAddedOrExplicitItems()) if lo else set()
src, dst, spec = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3])
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src, dst)
st = Usd.Stage.Open(str(dst / "scene.usda"))
fre = re.compile(spec.get("film", "."))
F = Sdf.ValueTypeNames.Float
log = {"film_prims": [], "mats": [], "bodies": []}
mats_done = set()
for p in st.Traverse():
    if "OmniPhysicsSurfaceDeformableSimAPI" in schemas(p) and fre.search(p.GetName()):
        log["film_prims"].append(str(p.GetPath()))
        if "ro" in spec: p.GetAttribute("physxCollision:restOffset").Set(float(spec["ro"]))
        if "co" in spec: p.GetAttribute("physxCollision:contactOffset").Set(float(spec["co"]))
        if "iters" in spec:
            if "PhysxBaseDeformableBodyAPI" not in schemas(p): p.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
            p.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(spec["iters"]))
        if "fattrs" in spec:  # {"physxDeformableBody:collisionPairUpdateFrequency": ["uint", 4], ...}
            for api in ("PhysxBaseDeformableBodyAPI", "PhysxSurfaceDeformableBodyAPI"):
                if api not in schemas(p): p.AddAppliedSchema(api)
            T = {"uint": Sdf.ValueTypeNames.UInt, "bool": Sdf.ValueTypeNames.Bool, "float": F}
            for k, (t, v) in spec["fattrs"].items():
                p.CreateAttribute(k, T[t]).Set({"uint": int, "bool": bool, "float": float}[t](v))
        if "rest" in spec:
            if spec["rest"] == "flat": p.RemoveProperty("omniphysics:restBendAnglesDefault")
            else: p.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set(spec["rest"])
        if "mat" in spec:
            rel = p.GetRelationship("material:binding:physics")
            for t in (rel.GetTargets() if rel else []):
                if str(t) in mats_done: continue
                mats_done.add(str(t)); m = st.GetPrimAtPath(t)
                for k, v in spec["mat"].items():
                    m.CreateAttribute(f"omniphysics:{k}", F).Set(float(v))
                log["mats"].append(str(t))
if spec.get("body"):
    bre = re.compile(spec["body"])
    for p in st.Traverse():
        if p.HasAPI(UsdPhysics.RigidBodyAPI) and bre.search(p.GetName()):
            log["bodies"].append(str(p.GetPath()))
            if "body_iters" in spec:  # DIAGNOSTIC: rigid position iterations (and the articulation root's, if any)
                p.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(spec["body_iters"]))
                for q in (p, p.GetParent()):
                    if "PhysxArticulationAPI" in schemas(q) or q.HasAPI(UsdPhysics.ArticulationRootAPI):
                        q.CreateAttribute("physxArticulation:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(spec["body_iters"]))
            if "body_ccd" in spec: p.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(bool(spec["body_ccd"]))
            for c in Usd.PrimRange(p):
                if c.HasAPI(UsdPhysics.CollisionAPI):
                    if "PhysxCollisionAPI" not in schemas(c): c.AddAppliedSchema("PhysxCollisionAPI")
                    if "body_co" in spec: c.CreateAttribute("physxCollision:contactOffset", F).Set(float(spec["body_co"]))
                    if "body_ro" in spec: c.CreateAttribute("physxCollision:restOffset", F).Set(float(spec["body_ro"]))
if "seal_bf" in spec:  # DIAGNOSTIC ONLY: breakForce of joints under /root/Mechanisms/*seal*
    log["seal_joints"] = []
    for p in st.Traverse():
        a = p.GetAttribute("physics:breakForce")
        if a and a.HasAuthoredValue() and "seal" in str(p.GetPath()):
            a.Set(float(spec["seal_bf"])); log["seal_joints"].append(str(p.GetPath()))
if "hz" in spec:
    st.GetPrimAtPath("/root/PhysicsScene").GetAttribute("physxScene:timeStepsPerSecond").Set(int(spec["hz"]))
st.GetRootLayer().Save()
log["spec"] = spec
(dst / "vary.json").write_text(json.dumps(log, indent=1))
print("VARY", dst.name, len(log["film_prims"]), "films", len(log["mats"]), "mats", len(log["bodies"]), "bodies")
