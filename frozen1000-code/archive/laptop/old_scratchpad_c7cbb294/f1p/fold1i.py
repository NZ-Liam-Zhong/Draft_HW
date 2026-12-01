"""fold1i.py S OUT INSERT_U [r_left r_photo]: fixer1i, 019fe0df wallet trifold goal SHAPE.
Isometric fold of the exported wallet sim mesh (start shape) about its two panel hinges (local u=+-0.0625, three
0.125 panels per REPORT.md): left panel first (folds onto the middle), then the photo panel (+tab) on top, the photo
insert carried rigidly with the photo panel (flipped, so it lies between photo and left panels). Rest shape untouched
(goal writes points only); lengths along u preserved by the arc map. Layer radii from a clearance search."""
import json,sys,math,os,numpy as np
from pxr import Usd,UsdGeom
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
S,OUT=sys.argv[1:3];  os.makedirs(OUT,exist_ok=True)
B=S+"/acc_bundle/isaac"; st=Usd.Stage.Open(B+"/scene.usda"); xc=UsdGeom.XformCache()
p=st.GetPrimAtPath("/root/Deformables/wallet"); M=np.array(xc.GetLocalToWorldTransform(p)).T
v=np.array(UsdGeom.Mesh(p).GetPointsAttr().Get(),float); W=(M[:3,:3]@v.T).T+M[:3,3]
tri=np.array(p.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1,3)
man=json.load(open(B+"/manifest.json")); PS=man["particle_sets"]["wallet"]; bp=man["body_poses_xyz_xyzw"]
Y=math.radians(22); C=np.array([.16,-.01]); eu=np.array([math.cos(Y),math.sin(Y),0]); ev=np.array([-math.sin(Y),math.cos(Y),0])
Z0=0.751; TH=0.0014; GAP=0.0022
def loc(P): q=P[:,:2]-C; return np.c_[q@eu[:2],q@ev[:2],P[:,2]-Z0]
def wor(L): return np.c_[C[0]+L[:,0]*eu[0]+L[:,1]*ev[0], C[1]+L[:,0]*eu[1]+L[:,1]*ev[1], Z0+L[:,2]]
def fold(L,h,r,side):  # side=-1: points u<h fold over (left); +1: u>h
    L=L.copy(); s=(L[:,0]-h)*side; m=s>0; d=L[m,2]; ss=s[m]; th=np.minimum(ss/r,math.pi); rho=r-d
    flat=ss>math.pi*r
    un=np.where(flat, h+side*(-(ss-math.pi*r)), h+side*rho*np.sin(th))
    zn=np.where(flat, 2*r-d, r-rho*np.cos(th))
    L[m,0]=un; L[m,2]=zn; fm=m.copy(); fm[m]=flat; return L,fm  # flat part only (the arc joins the panel below by construction)
L0=loc(W); H=0.0625
ORDER=os.environ.get("ORDER","lf")  # lf: left folds first (photo on top); pf: photo first (left on top)
def build(rl,rp):
    if ORDER=="pf":
        L1,mp=fold(L0,H,rp,+1); L2,ml=fold(L1,-H,rl,-1); return L2,ml,mp
    L1,ml=fold(L0,-H,rl,-1); L2,mp=fold(L1,H,rp,+1); return L2,ml,mp
def clear(L,up,lo):
    t=cKDTree(L[lo][:,:2]); worst=1
    for i,q in zip(np.where(up)[0],L[up]):
        nb=t.query_ball_point(q[:2],0.004)
        if nb: worst=min(worst,q[2]-L[lo][nb][:,2].max())
    return worst
mid=~((L0[:,0]<-H)|(L0[:,0]>H))
# insert: rigid box half (.04125,.05076,.0006); start pose -> slide along u to IU (recorded), then flip with the photo panel
ip=np.array(bp["/root/Objects/photo_insert"]); iL=loc(ip[None,:3])[0]
def insert_corners(cu,cz,flip):
    hx,hy,hz=.04125,.05076,.0006; c=[]
    for a in(-1,1):
        for b in(-1,1):
            for e in(-1,1): c.append([cu+a*hx,iL[1]+b*hy,cz+e*hz])
    return np.array(c)
def place_insert(L2,ml,mp,rp):
    """smallest slide (along u, toward the tab) so the flipped insert clears the layers and the photo hinge arc"""
    hx,hy,hz=.04125,.05076,.0006; SEP=TH/2+.0004
    for sl in np.arange(0,0.0205,0.0005):
        cu=2*H+math.pi*rp-(iL[0]+sl)
        fp=(np.abs(L2[:,0]-cu)<hx+.002)&(np.abs(L2[:,1]-iL[1])<hy+.002)
        low=L2[((ml|mid) if ORDER=='lf' else mid)&fp]; up=L2[mp&fp]
        if not len(up): continue
        zlo=(low[:,2].max() if len(low) else 0)+SEP+hz; zhi=up[:,2].min()-SEP-hz
        if zhi<zlo: continue
        cz=(zlo+zhi)/2
        ok=True
        for du in (-hx,hx):
            for dz in (-hz,hz):
                pu=cu+du-H; pz=cz+dz-rp
                if pu>0 and math.hypot(pu,pz)>rp-SEP: ok=False
        if ok: return cu,cz,sl,(cz-hz)-(zlo-SEP-hz),(zhi+SEP+hz)-(cz+hz)
    return None
best=None; cands=[]
for rl in np.arange(0.0010,0.0100,0.0002):
    for rp in np.arange(0.0010,0.0120,0.0002):
        if ORDER=="lf":
            if cands and rl+rp>=min(c[0]+c[1] for c in cands): continue
        elif cands and rl+rp>=min(c[0]+c[1] for c in cands): continue
        L2,ml2,mp=build(rl,rp)
        top,bot=(mp,ml2) if ORDER=="lf" else (ml2,mp)
        if clear(L2,bot,mid)<GAP or clear(L2,top,bot)<GAP or clear(L2,top,mid)<GAP: continue
        pi_=place_insert(L2,ml2,mp,rp)
        if pi_ is None: continue
        cu,cz,sl,lo_c,up_c=pi_; cands.append((rl,rp,cu,cz,lo_c,up_c,iL[0]+sl)); break
best=min(cands,key=lambda c:c[0]+c[1]); IU=best[6]; best=best[:6]
rl,rp,cu,cz,lo_c,up_c=best; L2,ml,mp=build(rl,rp); G=wor(L2)
e=np.r_[tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]; l0=np.linalg.norm(W[e[:,0]]-W[e[:,1]],axis=1); l1=np.linalg.norm(G[e[:,0]]-G[e[:,1]],axis=1)
strain=(l1-l0)/l0
cl=G[PS["left_panel"]].mean(0); cp=G[PS["photo_panel"]].mean(0); dist=float(np.linalg.norm(cl-cp))
# insert world pose: slide then 180 deg about local v through the photo fold
qv=R.from_rotvec(math.pi*ev); q0=R.from_quat(ip[3:]); iw=wor(np.array([[cu,iL[1],cz]]))[0]; iq=(qv*q0).as_quat()
np.save(f"{OUT}/wallet_points.npy",G.astype(np.float32))
g=json.load(open(S+"/ref_doab/goal.json")); g.setdefault("deformable_points",{})["wallet"]={"file":"wallet_points.npy","frame":"world","n":int(len(G)),
 "source":f"fixer1i fold1i.py: the exported wallet sim mesh folded isometrically about its panel hinges u=+-{H} (order {ORDER}: left r={rl*1000:.1f} mm, photo+tab r={rp*1000:.1f} mm); rest shape unchanged"}
g["poses"]["/root/Objects/photo_insert"]=[*map(float,iw),*map(float,iq)]
json.dump(g,open(f"{OUT}/goal.json","w"),indent=1)
rep={"order":ORDER,"r_left_mm":rl*1000,"r_photo_mm":rp*1000,"insert_slide_u_mm":round((IU-iL[0])*1000,2),"clear_left_mid_mm":clear(L2,ml,mid)*1000,"clear_photo_left_mm":clear(L2,mp,ml)*1000,"insert_start_u":float(iL[0]),"insert_clear_mm":[lo_c*1000,up_c*1000],
 "left_photo_centroid_dist_m":dist,"edge_strain_p95_abs":float(np.quantile(np.abs(strain),.95)),"edge_strain_max_abs":float(np.abs(strain).max()),
 "goal_z_range":[float(G[:,2].min()),float(G[:,2].max())],"photo_insert_pose":g["poses"]["/root/Objects/photo_insert"]}
json.dump(rep,open(f"{OUT}/fold_report.json","w"),indent=1); print(json.dumps(rep))
