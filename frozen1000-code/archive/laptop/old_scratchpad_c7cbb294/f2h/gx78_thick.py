"""gx78_thick.py SCENE_USDA : GX011078 containers 2/4/6/8 (fixer2h). The NAS export collides them only through an invisible
bounding box (__FixloopThickCollider, 82x117x128 mm for cup 1) with their own mesh pieces disabled; a box cannot enter a ring.
Their own collider pieces are re-enabled (convexDecomposition pieces for cups 2/4, convexHull pieces for tubes 6/8 -- exactly
as their siblings 3/5/7 ship) and the box is disabled."""
import sys
from pxr import Usd, UsdPhysics
st = Usd.Stage.Open(sys.argv[1])
for i in (2, 4, 6, 8):
    b = st.GetPrimAtPath(f"/World/asset_{i:04d}/authored/base_link"); n = 0
    for p in Usd.PrimRange(b):
        if not p.HasAPI(UsdPhysics.CollisionAPI): continue
        if p.GetName() == "__FixloopThickCollider":
            p.GetAttribute("physics:collisionEnabled").Set(False); p.SetCustomDataByKey("fixer2h", "disabled: bounding-box proxy cannot seat in a ring; own pieces re-enabled")
        elif p.GetName().startswith("collision_"):
            p.GetAttribute("physics:collisionEnabled").Set(True); p.SetCustomDataByKey("fixer2h", "re-enabled (replaces the bounding-box proxy)"); n += 1
    print(i, "pieces on", n)
st.GetRootLayer().Save()
