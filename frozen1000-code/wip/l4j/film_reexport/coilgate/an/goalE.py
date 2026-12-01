import sys, json, numpy as np
from pxr import Usd, Gf
from scipy.spatial.transform import Rotation as R
usd, goal = sys.argv[1], sys.argv[2]
s=Usd.Stage.Open(usd); g=json.load(open(goal))['poses']
root='/root/Rods/spring_cord'
def bundle_pose(p):
    t=p.GetAttribute('xformOp:translate').Get(); o=p.GetAttribute('xformOp:orient').Get()
    return np.array(t), R.from_quat([*o.GetImaginary(), o.GetReal()])
def goal_pose(path):
    v=g[path]; return np.array(v[:3]), R.from_quat(v[3:7])
segs={}; joints=[]
for p in s.GetPrimAtPath(root).GetChildren():
    n=p.GetName()
    if n.startswith('seg_'):
        c=s.GetPrimAtPath(str(p.GetPath())+'/collider')
        segs[n]=dict(prim=p, r=c.GetAttribute('radius').Get(), h=c.GetAttribute('height').Get())
    elif n.startswith('joint_'): joints.append(p)
def jf(p,i,pose):
    b=str(p.GetRelationship(f'physics:body{i}').GetTargets()[0]).split('/')[-1]
    lp=np.array(p.GetAttribute(f'physics:localPos{i}').Get()); lr=p.GetAttribute(f'physics:localRot{i}').Get()
    t,r=pose(b); rr=r*R.from_quat([*lr.GetImaginary(), lr.GetReal()])
    return t+r.apply(lp), rr
def att(p,k,d=0.0):
    a=p.GetAttribute(k); return a.Get() if a and a.Get() is not None else d
for tag,pose in (('start',lambda b: bundle_pose(segs[b]['prim'])),('goal',lambda b: goal_pose(f'{root}/{b}'))):
    Eb=Et=Ez=0; rows=[]
    for p in joints:
        x0,r0=jf(p,0,pose); x1,r1=jf(p,1,pose)
        rv=(r0.inv()*r1).as_rotvec(); dz=r0.inv().apply(x1-x0)
        kb=att(p,'drive:rotX:physics:stiffness'); kt=att(p,'drive:rotZ:physics:stiffness'); kz=att(p,'drive:transZ:physics:stiffness')
        # angular drive stiffness in USD is per degree
        eb=0.5*kb*(np.degrees(rv[0])**2+np.degrees(rv[1])**2); et=0.5*kt*np.degrees(rv[2])**2; ez=0.5*kz*dz[2]**2
        Eb+=eb; Et+=et; Ez+=ez
        rows.append((p.GetName(), np.degrees(np.hypot(rv[0],rv[1])), np.degrees(rv[2]), dz[2]*1e3, np.hypot(dz[0],dz[1])*1e3))
    print(f'== {tag}: E_bend {Eb*1e3:.3f} mJ  E_twist {Et*1e3:.3f} mJ  E_axial {Ez*1e3:.3f} mJ')
    a=np.array([r[1:] for r in rows])
    print('   bend deg max %.1f mean %.1f | twist deg max %.1f | axial gap mm max %.2f min %.2f | lateral mm max %.2f'%(a[:,0].max(),a[:,0].mean(),abs(a[:,1]).max(),a[:,2].max(),a[:,2].min(),a[:,3].max()))
    if tag=='goal':
        for r in rows: print('   %s bend %.1f twist %.1f dz %.2f lat %.2f'%r)
    # capsule-capsule overlap (non-adjacent segments)
    caps=[]
    for n in sorted(segs):
        t,r=pose(n); ax=r.apply([0,0,1])*segs[n]['h']/2; caps.append((n,t-ax,t+ax,segs[n]['r']))
    def segdist(p1,q1,p2,q2):
        best=1e9
        for a in np.linspace(0,1,21):
            x=p1+(q1-p1)*a; d=q2-p2; u=np.clip(np.dot(x-p2,d)/np.dot(d,d),0,1); best=min(best,np.linalg.norm(x-p2-d*u))
        return best
    ov=[]
    for i in range(len(caps)):
        for j in range(i+2,len(caps)):
            if (i,j)==(0,len(caps)-1): continue
            d=segdist(caps[i][1],caps[i][2],caps[j][1],caps[j][2]); pen=caps[i][3]+caps[j][3]-d
            if pen>0: ov.append((caps[i][0],caps[j][0],round(pen*1e3,2)))
    print('   non-adjacent capsule overlaps:',len(ov),'max pen mm',max([o[2] for o in ov],default=0), ov[:6])
