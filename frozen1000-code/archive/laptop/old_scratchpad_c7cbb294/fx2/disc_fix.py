"""disc_fix.py SCENE_USDA SCALE BODY... : discs thinner along their axis (local z) to match the source's compartment capacity, and
capped depenetration (0.3 m/s) so an overlap is pushed out gently instead of firing the part away (fixer2)."""
import sys
from pxr import Usd, UsdGeom, Gf, Sdf, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); s = float(sys.argv[2])
for bp in sys.argv[3:]:
    p = st.GetPrimAtPath(bp); x = UsdGeom.Xformable(p)
    ops = [o.GetOpName() for o in x.GetOrderedXformOps()]
    if "xformOp:scale:fixer2" not in ops:
        x.AddScaleOp(UsdGeom.XformOp.PrecisionDouble, "fixer2").Set(Gf.Vec3d(1, 1, s))
    p.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float).Set(0.3)
    p.SetCustomDataByKey("fixer2", f"disc thickness x{s} (source: compartment 1 holds 6 on edge); maxDepenetrationVelocity 0.3 (stacked/adjacent discs were fired up to 292 m)")
st.GetRootLayer().Save(); print("fixed", len(sys.argv) - 3)
