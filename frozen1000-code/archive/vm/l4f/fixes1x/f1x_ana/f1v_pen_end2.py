import sys,json,numpy as np
from pxr import Usd,UsdGeom,Gf
sd=sys.argv[1]; run=sys.argv[2]
st=Usd.Stage.Open(sd+"/acc_bundle/isaac/scene.usda")
g=json.load(open(sd+"/"+run+"/goal.json"))
def M(p): return np.array(UsdGeom.Xformable(st.GetPrimAtPath(p)).ComputeLocalToWorldTransform(0),float)
def q2m(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def T(p,R): A=np.eye(4); A[:3,:3]=R; A[:3,3]=p; return A
PEN=0.001
import glob
FILM=sys.argv[3]; R1=json.load(open(sys.argv[4]))
ORIG={}
PZ=json.load(open(sys.argv[5]))
for c in R1["checks"]:
    a=c.get("check",{}).get("args",{})
    if str(a.get("a","")).startswith("case_") and "origin" in c.get("detail",{}): ORIG[int(a["a"][5:])]=c["detail"]["origin"]
print("orig",ORIG, "pass",R1.get("pass"), R1.get("deformable_goal_interpenetration"))
for i,o in ((1,"Object"),(2,"Object_2"),(3,"Object_3")):
    root="/root/Robots/"+o
    gp=PZ[root+"/base"]; Wb=T(gp[:3],q2m(gp[3:]))
    j=st.GetPrimAtPath(root+"/hinge")
    lp0=np.array(j.GetAttribute("physics:localPos0").Get(),float); lr0=j.GetAttribute("physics:localRot0").Get()
    lp1=np.array(j.GetAttribute("physics:localPos1").Get(),float); lr1=j.GetAttribute("physics:localRot1").Get()
    def gq(q): return q2m([*q.GetImaginary(),q.GetReal()])
    ang=np.radians(g["joints"][root+"/hinge"]); c,s=np.cos(ang),np.sin(ang); Rx=np.array([[1,0,0],[0,c,-s],[0,s,c]])
    Wl=Wb@T(lp0,gq(lr0))@T([0,0,0],Rx)@np.linalg.inv(T(lp1,gq(lr1)))
    lpz=PZ[root+"/lid"]; Wl=T(lpz[:3],q2m(lpz[3:]))
    Rr=Wb[:3,:3].T@Wl[:3,:3]; print(root,"lid_vs_base_deg",round(float(np.degrees(np.arccos(np.clip((np.trace(Rr)-1)/2,-1,1)))),2),"base_tilt_deg",round(float(np.degrees(np.arccos(np.clip(Wb[2,2],-1,1)))),2),"base_z",round(gp[2],4))
    obbs=[]
    for body,Wbody in (("base",Wb),("lid",Wl)):
        Mb=M(root+"/"+body)
        for ch in st.GetPrimAtPath(root+"/"+body).GetChildren():
            if not ch.IsA(UsdGeom.Cube): continue
            rel=M(str(ch.GetPath()))@np.linalg.inv(Mb)   # row-vector convention
            corners=np.array([[x,y,z,1] for x in(-1,1) for y in(-1,1) for z in(-1,1)])@rel  # in body frame
            lo,hi=corners[:,:3].min(0),corners[:,:3].max(0)
            obbs.append((str(ch.GetPath()).split("/")[-2]+"/"+ch.GetName(),lo,hi,Wbody))
    film=np.load(FILM%i)
    R=Wb[:3,:3]; fp=Wb[:3,3]
    allc=[]
    for nm,lo,hi,W in obbs:
        cc=np.array([[x,y,z] for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])])
        allc.append(((cc@W[:3,:3].T+W[:3,3])-fp)@R)
    cc=np.concatenate(allc); hlo,hhi=cc.min(0)+PEN,cc.max(0)-PEN
    L=(film-fp)@R
    cand=np.where(np.all((L>hlo)&(L<hhi),1))[0]
    dirs=np.vstack([R[:,k] for k in range(3)]+[-R[:,k] for k in range(3)])
    hits=[]
    for ix in cand:
        x=film[ix]; why=None
        for nm,lo,hi,W in obbs:
            xl=(x-W[:3,3])@W[:3,:3]
            if np.all((xl>lo+PEN)&(xl<hi-PEN)): why="solid:"+nm; break
        if why is None:
            blk=[]
            for d in dirs:
                hn=None
                for nm,lo,hi,W in obbs:
                    o_,dl=(x-W[:3,3])@W[:3,:3],d@W[:3,:3]; t0,t1=0,np.inf; ok=True
                    for k in range(3):
                        if abs(dl[k])<1e-12:
                            if o_[k]<lo[k] or o_[k]>hi[k]: ok=False;break
                        else:
                            ta,tb=(lo[k]-o_[k])/dl[k],(hi[k]-o_[k])/dl[k]; t0,t1=max(t0,min(ta,tb)),min(t1,max(ta,tb))
                    if ok and t0<=t1: hn=nm;break
                if hn is None: break
                blk.append(hn)
            if len(blk)==6: why="enclosed:"+",".join(blk)
        if why: hits.append((int(ix),np.round(L[ix]*1000,1).tolist(),why))
    print("case_%d"%i,"n_film",len(film),"cand",len(cand),"count",len(hits),"hull_mm",np.round(hlo*1000,1).tolist(),np.round(hhi*1000,1).tolist())
    for h in hits[:12]: print("  ",h)
