"""pile.py SCENE TASK GOAL_IN GOAL_OUT SUPPORT TOP GAP STEP : place each OnTop subject of SUPPORT flush-aligned in the support body frame, stacked (fixer2f)"""
import sys,json
from pxr import Usd,UsdGeom,Gf
sc,tk,gi,go,sup=sys.argv[1:6]; top,gap,step=map(float,sys.argv[6:9])
st=Usd.Stage.Open(sc); M=UsdGeom.XformCache().GetLocalToWorldTransform(st.GetPrimAtPath(sup))
q=M.ExtractRotationQuat(); qi=list(q.GetImaginary())+[q.GetReal()]
t=json.load(open(tk)); g=json.load(open(gi)); info=json.load(open(sc.rsplit("/",1)[0]+"/doab/doab_info.json"))["objects"]
byprim={o["body_prim"]:n for n,o in info.items()}
k=0
for c in t["success"]["checks"]:
    b=c["args"].get("b")
    if c["measure"]=="containment" and isinstance(b,dict) and b.get("frame")==sup:
        x0,y0,x1,y1=b["xy_ranges"]; cx=(x0+x1)/2; cy=(y0+y1)/2
        p=M.Transform(Gf.Vec3d(cx,cy,top+gap+k*step)); n=byprim[c["args"]["a"]]
        g["poses"][n]=[round(v,5) for v in p]+[round(v,6) for v in qi]; print(n,g["poses"][n][:3]); k+=1
json.dump(g,open(go,"w"),indent=1)
