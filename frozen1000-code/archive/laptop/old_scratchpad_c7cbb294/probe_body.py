"""probe_body.py <scene.usda> <body>...: print collider/filter info for bodies and what they rest on."""
import sys
from pxr import Usd, UsdPhysics, UsdGeom
s = Usd.Stage.Open(sys.argv[1])
for name in sys.argv[2:]:
    p = s.GetPrimAtPath(name)
    print("==", name, "valid", p.IsValid(), "schemas", p.GetAppliedSchemas())
    for a in p.GetAttributes():
        if "physics" in a.GetName().lower() or "physx" in a.GetName().lower():
            print("   ", a.GetName(), a.Get())
    for r in p.GetRelationships():
        print("   rel", r.GetName(), r.GetTargets())
    for c in Usd.PrimRange(p):
        if c == p: continue
        info = [c.GetTypeName(), [x for x in c.GetAppliedSchemas()]]
        ce = c.GetAttribute("physics:collisionEnabled")
        if ce: info.append(("collisionEnabled", ce.Get()))
        ap = c.GetAttribute("physics:approximation")
        if ap: info.append(("approx", ap.Get()))
        if c.IsA(UsdGeom.Mesh):
            pts = c.GetAttribute("points").Get(); info.append(("npts", len(pts) if pts else 0))
        info.append(("purpose", UsdGeom.Imageable(c).GetPurposeAttr().Get() if c.IsA(UsdGeom.Imageable) else None))
        print("   ", c.GetPath(), info)
# collision groups
for p in s.Traverse():
    if p.IsA(UsdPhysics.CollisionGroup):
        print("group", p.GetPath(), p.GetRelationship("physics:filteredGroups").GetTargets()[:5])
