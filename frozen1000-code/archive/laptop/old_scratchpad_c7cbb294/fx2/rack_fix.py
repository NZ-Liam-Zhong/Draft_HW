"""rack_fix.py SCENE_USDA BODY : replace a body's single convex-decomposition collider (which seals ring holes) with per-piece
colliders on its visual meshes: tori -> convexDecomposition (32 hulls each, holes kept), others -> convexHull. (fixer2)"""
import sys
from pxr import Usd, UsdPhysics, UsdGeom, Sdf
st = Usd.Stage.Open(sys.argv[1]); body = st.GetPrimAtPath(sys.argv[2]); n = 0
for p in Usd.PrimRange(body):
    if not p.IsA(UsdGeom.Mesh): continue
    if p.HasAPI(UsdPhysics.CollisionAPI):
        UsdPhysics.CollisionAPI(p).CreateCollisionEnabledAttr(False); p.SetCustomDataByKey("fixer2", "disabled: one 32-hull decomposition of the whole rack sealed all 48 ring holes"); continue
    UsdPhysics.CollisionAPI.Apply(p); mc = UsdPhysics.MeshCollisionAPI.Apply(p)
    if "Torus" in p.GetName():
        mc.CreateApproximationAttr("convexDecomposition")
        p.AddAppliedSchema("PhysxConvexDecompositionCollisionAPI")
        p.CreateAttribute("physxConvexDecompositionCollision:maxConvexHulls", Sdf.ValueTypeNames.Int).Set(24)
        p.CreateAttribute("physxConvexDecompositionCollision:voxelResolution", Sdf.ValueTypeNames.Int).Set(200000)
    else:
        mc.CreateApproximationAttr("convexHull")
    p.SetCustomDataByKey("fixer2", "per-piece collider (ring holes open)"); n += 1
st.GetRootLayer().Save(); print("per-piece colliders:", n)
