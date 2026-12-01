# fg1: flat cleaning_cloth goal laid on the start-state pile inside cloth_return_region (GX011507_26a)
import sys,json,math
sys.path.insert(0,sys.argv[4])
import npy
from pxr import Usd,UsdGeom
usd,goal_in,out_dir=sys.argv[1:4]
X0,X1,YC=0.650,0.848,-0.085   # cloth x extent (inside crate wall x=0.852), y centre of region
st=Usd.Stage.Open(usd); xc=UsdGeom.XformCache()
R=[tuple(v) for v in st.GetPrimAtPath('/root/Deformables/cleaning_cloth').GetAttribute('omniphysics:restShapePoints').Get()]
C=25; NR=len(R)//C
d=math.dist
# rest arc lengths along rows (r: x dir) and cols (c: y dir), averaged
ar=[0.0]
for r in range(NR-1): ar.append(ar[-1]+sum(d(R[r*C+c],R[(r+1)*C+c]) for c in range(C))/C)
ac=[0.0]
for c in range(C-1): ac.append(ac[-1]+sum(d(R[r*C+c],R[r*C+c+1]) for r in range(NR))/NR)
k=0.995
sx=(X1-X0)/ar[-1]; print('row arc',ar[-1],'col arc',ac[-1],'x scale',sx)
assert sx<=1.0
# start-state height samples (pile under the region)
H=[]
for p in st.Traverse():
    s=str(p.GetPath())
    if not p.IsA(UsdGeom.Mesh) or 'cleaning_cloth' in s or s.endswith('/pouch_1') or '/Robots' in s: continue
    if not (s.startswith('/root/Deformables') or s.startswith('/root/Objects')): continue
    M=xc.GetLocalToWorldTransform(p); pts=UsdGeom.Mesh(p).GetPointsAttr().Get()
    if not pts: continue
    for v in pts:
        w=M.Transform(v)
        if 0.62<w[0]<0.87 and -0.21<w[1]<0.04 and w[2]<0.80: H.append((w[0],w[1],w[2]))
print('height samples',len(H))
def h(x,y,r=0.020):
    z=[q[2] for q in H if (q[0]-x)**2+(q[1]-y)**2<r*r]
    return max(z) if z else None
XW=0.852; ZW=0.700; HANG=0.048   # crate wall outer x, wall top z, cloth length hanging outside the wall
def hb(x,y):
    z=[q[2] for q in H if (q[0]-x)**2+(q[1]-y)**2<0.025**2]
    return max(z) if z else ZW
_prof={}
YLO,YHI=YC-ac[-1]/2*k,YC+ac[-1]/2*k
def hrow(x):  # max over the whole cloth width: rows stay straight lines across y (no stretch across the cloth)
    z=[q[2] for q in H if abs(q[0]-x)<0.025 and YLO-0.01<q[1]<YHI+0.01]
    return max(z) if z else ZW
def surf(x,y):
    y=0.0
    # slope-limited (|dz/dx|<=1) upper envelope of the pile along the column: cloth bridges pits
    if y not in _prof:
        xs=[XW-0.001*i for i in range(0,231)]
        zs=[max(hrow(xx),ZW) for xx in xs]
        _prof[y]=(xs,[max(zj-abs(xi-xj) for xj,zj in zip(xs,zs)) for xi in xs])
    xs,zs=_prof[y]; i=min(max(int(round((XW-x)/0.001)),0),len(xs)-1)
    return zs[i]+0.0025
P=[None]*(NR*C)
for c in range(C):
    y=YC+(ac[c]-ac[-1]/2)*k
    pts=[]
    # rows from the hanging end (r=0 at the bottom of the hang, outside the wall) inward
    zt=surf(XW,y)
    for r in range(NR):
        s_=ar[r]*k
        if s_<=HANG:
            pts.append([XW+0.003, y, zt-(HANG-s_)])
        else:
            break
    x,z=XW+0.003,zt
    if pts: x,z=pts[-1][0],pts[-1][2]
    first=True
    while len(pts)<NR:
        r=len(pts); ds=(ar[r]-ar[r-1])*k if r>0 else 0.0
        if first and r>0 and pts[-1][2]<zt-1e-9:  # finishing the hang: go up to the wall top first
            ds-= (zt-pts[-1][2]); x,z=XW+0.003,zt
        first=False
        lo,hi=0.0,ds
        for _ in range(30):
            m=(lo+hi)/2; xn=x-m; zn=surf(xn,y)
            if math.hypot(m,zn-z)>ds: hi=m
            else: lo=m
        x=x-lo; z=surf(x,y); pts.append([x,y,z])
    for r in range(NR): P[r*C+c]=pts[r]
inr=sum(1 for p in P if 0.72-0.001<=p[0]<=0.88+0.001 and -0.19-0.001<=p[1]<=0.02+0.001 and 0.64-0.001<=p[2]<=0.79+0.001)/len(P)
print('z range',min(p[2] for p in P),max(p[2] for p in P),'frac in region',round(inr,3))
g=json.load(open(goal_in))
g['poses'].pop('cleaning_cloth',None)
g['deformable_points']['cleaning_cloth']={'file':'cleaning_cloth_points.npy','frame':'world','n':len(P),
 'source':'fg1 2026-11-15: cleaning_cloth laid flat (rest arc lengths x0.995) on the start-state pouch pile inside cloth_return_region, over the source_crate wall (x 0.852, top 0.700) with 48 mm hanging outside, in-crate part on the slope-limited (|dz/dx|<=1) envelope of the pile max across the cloth width (rows straight across y, all edge lengths = rest x0.995), arc lengths preserved per column, centred y -0.085, 2.5 mm above it'}
json.dump(g,open(out_dir+'/goal.json','w'),indent=1)
npy.save(out_dir+'/cleaning_cloth_points.npy',P)
