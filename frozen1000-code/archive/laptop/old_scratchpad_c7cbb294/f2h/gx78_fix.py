"""gx78_fix.py SCENE_USDA : GX011078 option A scene-geometry fix (fixer2h, coordinator decision, capacity precedent).
1. Each of the rack's 48 ring holders is rebuilt as a wire ring: same centre and outer radius (43.3 mm), tube radius 3 mm
   (was 12.5 mm), hole 74.6 mm (was 36.6 mm). Visual torus points are remapped (topology kept); the torus mesh collider is
   disabled and replaced by 24 capsules (r 3 mm) along the wire centreline (r 40.3 mm), invisible, on the rack body.
2. existing_rack_cups: its single 32-hull decomposition (spanning nearly the whole rack, sealing 44 of 48 rings) is disabled.
   Items in the lower half of the rack (rows r4-r7, ring z <= -0.136 rack frame) get one convexHull collider each; items in
   rows r1-r3 are hidden (source: pre-existing cups occupy the LOWER rows; with the twin's 86 mm row pitch and 128-155 mm
   containers, items in r1-r3 would interpenetrate any container hung in the top rows)."""
import sys, math, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf, Sdf
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
rack = st.GetPrimAtPath("/World/asset_0001/authored/base_link"); Mr = np.array(xc.GetLocalToWorldTransform(rack)); Mri = np.linalg.inv(Mr)
TUBE, NCAP = 0.003, 24; nring = 0
wire_root = UsdGeom.Xform.Define(st, rack.GetPath().AppendChild("ring_wire_fixer2h"))
wire_root.GetPrim().SetCustomDataByKey("fixer2h", "capsule colliders of the wire ring holders (tube r 3 mm)")
for p in list(Usd.PrimRange(rack)):
    if not (p.IsA(UsdGeom.Mesh) and "Torus" in p.GetName()): continue
    m = UsdGeom.Mesh(p); Ml = np.array(xc.GetLocalToWorldTransform(p)) @ Mri
    assert np.allclose(Ml, np.eye(4), atol=1e-6), p.GetPath()   # torus points are in the rack body frame
    P = np.array(m.GetPointsAttr().Get(), float); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    Rout = float(((hi - lo)[0] + (hi - lo)[1]) / 4); t0 = float((hi - lo)[2] / 2); R0 = Rout - t0; R1 = Rout - TUBE
    d = P - c; rxy = np.hypot(d[:, 0], d[:, 1]); u = np.c_[d[:, 0] / rxy, d[:, 1] / rxy, np.zeros(len(d))]
    v = d - u * R0; Q = c + u * R1 + v * (TUBE / t0)
    m.GetPointsAttr().Set([Gf.Vec3f(*map(float, q)) for q in Q])
    ext = m.GetExtentAttr()
    if ext: ext.Set([Gf.Vec3f(*map(float, Q.min(0))), Gf.Vec3f(*map(float, Q.max(0)))])
    UsdPhysics.CollisionAPI.Apply(p).CreateCollisionEnabledAttr(False)
    p.SetCustomDataByKey("fixer2h", f"wire ring: tube {t0*1000:.1f}->{TUBE*1000:.1f} mm, outer r {Rout*1000:.1f} mm kept, hole {2*(R0-t0)*1000:.1f}->{2*(R1-TUBE)*1000:.1f} mm; collider = capsules in ring_wire_fixer2h/{p.GetName()}")
    g = UsdGeom.Xform.Define(st, wire_root.GetPath().AppendChild(p.GetName()))
    g.AddTranslateOp().Set(Gf.Vec3d(*map(float, c)))
    L = 2 * R1 * math.sin(math.pi / NCAP)
    for k in range(NCAP):
        a = 2 * math.pi * (k + 0.5) / NCAP
        cap = UsdGeom.Capsule.Define(st, g.GetPath().AppendChild(f"seg{k:02d}"))
        cap.CreateAxisAttr("Y"); cap.CreateRadiusAttr(TUBE); cap.CreateHeightAttr(L)
        cap.AddTranslateOp().Set(Gf.Vec3d(R1 * math.cos(a), R1 * math.sin(a), 0.0)); cap.AddRotateZOp().Set(math.degrees(a))
        UsdPhysics.CollisionAPI.Apply(cap.GetPrim()); cap.CreateVisibilityAttr("invisible")
    nring += 1
# existing rack cups
ex = st.GetPrimAtPath("/World/asset_0014/authored/base_link"); blob = ex.GetChild("collision_0")
UsdPhysics.CollisionAPI(blob).CreateCollisionEnabledAttr(False)
blob.SetCustomDataByKey("fixer2h", "disabled: one 32-hull decomposition spanning rows r1-r7 sealed 44 of 48 rings; replaced by per-item hulls of the lower-row items")
kept = hidden = 0
for p in Usd.PrimRange(ex):
    if not (p.IsA(UsdGeom.Mesh) and "existing_rack_item" in p.GetName()): continue
    import re; row = int(re.search(r"_c\d+_r(\d+)_", p.GetName()).group(1))
    if row <= 3:
        UsdGeom.Imageable(p.GetParent()).MakeInvisible(); p.GetParent().SetCustomDataByKey("fixer2h", f"hidden: row r{row} (source: pre-existing cups occupy the lower rows)"); hidden += 1
    else:
        UsdPhysics.CollisionAPI.Apply(p); UsdPhysics.MeshCollisionAPI.Apply(p).CreateApproximationAttr("convexHull")
        p.SetCustomDataByKey("fixer2h", f"per-item convexHull collider (row r{row}, lower half)"); kept += 1
st.GetRootLayer().Save(); print("rings", nring, "items kept", kept, "hidden", hidden)
