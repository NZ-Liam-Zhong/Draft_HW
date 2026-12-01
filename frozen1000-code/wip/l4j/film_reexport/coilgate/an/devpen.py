import sys, json, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as R
s=Usd.Stage.Open(sys.argv[1]); g=json.load(open(sys.argv[2]))['poses']
xc=UsdGeom.XformCache()
def M(p): return np.array(xc.GetLocalToWorldTransform(p)).T  # column-vector 4x4
hous=s.GetPrimAtPath('/root/Robots/Device/housing'); Mh=M(hous)
v=g['red_device']; Gh=np.eye(4); Gh[:3,:3]=R.from_quat(v[3:7]).as_matrix(); Gh[:3,3]=v[:3]
boxes=[]
for p in Usd.PrimRange(s.GetPrimAtPath('/root/Robots/Device')):
    if p.GetTypeName()=='Cube' and p.HasAPI(UsdPhysics.CollisionAPI):
        rel=np.linalg.inv(Mh)@M(p); W=Gh@rel  # goal world of unit cube scaled by size
        if str(p.GetPath()).startswith('/root/Robots/Device/housing')==False:
            b=p
            while b and not b.HasAPI(UsdPhysics.RigidBodyAPI): b=b.GetParent()
            key={'/root/Robots/Device/button':'red_device'}.get(str(b.GetPath()))
        boxes.append((p.GetName(), W, p.GetAttribute('size').Get()/2))
def boxdist(x,W,h):
    A=W[:3,:3]; sc=np.linalg.norm(A,axis=0); Rm=A/sc; l=Rm.T@(x-W[:3,3]); e=h*sc
    q=np.abs(l)-e; out=np.linalg.norm(np.maximum(q,0)); inside=min(max(q.max(),-1e9),0)
    return out+inside
res=[]
for p in s.GetPrimAtPath('/root/Rods/spring_cord').GetChildren():
    if not p.GetName().startswith('seg_'): continue
    c=s.GetPrimAtPath(str(p.GetPath())+'/collider'); r=c.GetAttribute('radius').Get(); h=c.GetAttribute('height').Get()
    v=g['/root/Rods/spring_cord/'+p.GetName()]; t=np.array(v[:3]); ax=R.from_quat(v[3:7]).apply([0,0,1])
    best=(1e9,None)
    for a in np.linspace(-h/2,h/2,15):
        x=t+ax*a
        for n,W,hh in boxes:
            d=boxdist(x,W,hh)
            if d<best[0]: best=(d,n)
    res.append((p.GetName(),best[0]*1e3,best[1],r*1e3))
for n,d,b,r in res: print('%s axis-to-device %.2f mm (%s) radius %.2f -> pen %.2f mm'%(n,d,b,r,max(0,r-d)))
print('segments penetrating device:',sum(1 for x in res if x[3]-x[1]>0),'max pen %.2f mm'%max(x[3]-x[1] for x in res))
