import sys
from pxr import Usd, UsdGeom, UsdPhysics
st=Usd.Stage.Open(sys.argv[1])
for b in sys.argv[2:]:
    out=[]
    for p in Usd.PrimRange(st.GetPrimAtPath(b)):
        if p.HasAPI(UsdPhysics.CollisionAPI):
            en=p.GetAttribute("physics:collisionEnabled").Get(); out.append(f"{p.GetName()}:{p.GetAttribute('physics:approximation').Get() if p.IsA(UsdGeom.Mesh) else p.GetTypeName()}:{'on' if en in (None,True) else 'off'}")
    rb=st.GetPrimAtPath(b); print(b.split('/')[2], "mass",rb.GetAttribute("physics:mass").Get(), out)
