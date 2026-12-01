import sys
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
for p in Usd.PrimRange(st.GetPrimAtPath(sys.argv[2])):
    ops=UsdGeom.Xformable(p).GetOrderedXformOps() if p.IsA(UsdGeom.Xformable) else []
    w=xc.GetLocalToWorldTransform(p).ExtractTranslation() if p.IsA(UsdGeom.Xformable) else None
    attrs={a.GetName():a.Get() for a in p.GetAttributes() if a.GetName().startswith(("physics:","physx")) and a.HasAuthoredValue()}
    print(p.GetPath(), p.GetTypeName(), p.GetAppliedSchemas(), [(o.GetOpName(), o.Get()) for o in ops], "W", w, attrs, {k:v for k,v in p.GetCustomData().items()} if p.GetCustomData() else "")
