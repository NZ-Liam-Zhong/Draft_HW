import json,sys,numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
S=sys.argv[1]
st=Usd.Stage.Open(f"{S}/acc_bundle/isaac/scene.usda")
g=json.load(open(f"{S}/ref_doab/goal.json"))
def M(prim): 
    m=UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0); return np.array(m,float).T  # column-vector form
def qm(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def T(v): t=np.eye(4); t[:3,:3]=qm(v[3:7]); t[:3,3]=v[:3]; return t
lab=st.GetPrimAtPath("/root/Deformables/adhesive_label")
P=np.array(UsdGeom.Mesh(lab).GetPointsAttr().Get(),float); Ml=M(lab)
Pw=P@Ml[:3,:3].T+Ml[:3,3]
Pg=Pw@ (T(g["poses"]["adhesive_label"])@np.linalg.inv(Ml))[:3,:3].T + (T(g["poses"]["adhesive_label"])@np.linalg.inv(Ml))[:3,3]
print("label start centroid",Pw.mean(0).round(4),"goal centroid",Pg.mean(0).round(4),"goal lo",Pg.min(0).round(4),"hi",Pg.max(0).round(4))
dev=st.GetPrimAtPath("/root/Objects/red_device"); Md=M(dev)
pts=[]
for p in Usd.PrimRange(dev):
    if p.IsA(UsdGeom.Mesh) or p.IsA(UsdGeom.Cube):
        b=UsdGeom.Imageable(p).ComputeLocalBound(0,"default").ComputeAlignedRange()
        print(" sub",p.GetPath(),p.GetTypeName(),"purpose",UsdGeom.Imageable(p).GetPurposeAttr().Get(), [round(x,4) for x in b.GetMin()],[round(x,4) for x in b.GetMax()], "coll", p.HasAPI(UsdPhysics.CollisionAPI))
print("device usd pose t",Md[:3,3].round(4),"goal",g["poses"]["red_device"])
Mg=T(g["poses"]["red_device"])
print("device goal R z axis",Mg[:3,2].round(3))
# label in device frame at goal
L=(Pg-Mg[:3,3])@Mg[:3,:3]; print("label in device frame lo",L.min(0).round(4),"hi",L.max(0).round(4),"centroid",L.mean(0).round(4))
