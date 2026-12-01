import sys
from pxr import Usd, UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); mode=sys.argv[2]; n=0
EI,GJ=2.5735e-5,1.7748e-5
for p in st.Traverse():
    s=str(p.GetPath())
    if not s.startswith("/root/Rods/spring_cord/joint_"): continue
    if mode=="lockz" and p.HasAPI(UsdPhysics.DriveAPI,"transZ"):
        p.RemoveAPI(UsdPhysics.DriveAPI,"transZ")
        for a in list(p.GetAttributes()):
            if a.GetName().startswith("drive:transZ"): p.RemoveProperty(a.GetName())
        l=UsdPhysics.LimitAPI.Apply(p,"transZ"); l.CreateLowAttr(1.0); l.CreateHighAttr(-1.0); n+=1
    if mode=="stiff":
        # straight-wire joint stiffness (EI/span, GJ/span), span = |localPos0|+|localPos1|
        a0=p.GetAttribute("physics:localPos0").Get(); a1=p.GetAttribute("physics:localPos1").Get()
        span=abs(a0[2])+abs(a1[2])
        for ax,k in (("rotX",EI),("rotY",EI),("rotZ",GJ)):
            p.GetAttribute(f"drive:{ax}:physics:stiffness").Set(k/span); p.GetAttribute(f"drive:{ax}:physics:damping").Set(0.002*k/span)
        n+=1
st.GetRootLayer().Save(); print(mode,n)
