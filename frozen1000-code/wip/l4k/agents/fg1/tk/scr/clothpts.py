import sys,json
from pxr import Usd,UsdGeom
st=Usd.Stage.Open(sys.argv[1]); p=st.GetPrimAtPath(sys.argv[2])
xc=UsdGeom.XformCache(); M=xc.GetLocalToWorldTransform(p)
pts=[M.Transform(v) for v in UsdGeom.Mesh(p).GetPointsAttr().Get()]
lo=[min(q[i] for q in pts) for i in range(3)]; hi=[max(q[i] for q in pts) for i in range(3)]
print(len(pts),'lo',[round(x,4) for x in lo],'hi',[round(x,4) for x in hi])
json.dump([[q[0],q[1],q[2]] for q in pts],open(sys.argv[3],'w'))
for c in p.GetChildren(): print(c.GetPath(), c.GetTypeName())
