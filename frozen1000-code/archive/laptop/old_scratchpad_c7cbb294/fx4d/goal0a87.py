import json, numpy as np, sys
u=np.array([0.961,-0.276]); u/=np.linalg.norm(u); v=np.array([-u[1],u[0]])
YAW=0.0
def inside(cen, x, y, m=0.002, half=(0.0465,0.066)):
    c,s_=np.cos(YAW),np.sin(YAW)
    for dx in (-0.0361,0.0361):
        for dy in (-0.0117,0.0117):
            p=np.array([x+c*dx-s_*dy,y+s_*dx+c*dy])-cen
            if abs(p@u)>half[0]-m or abs(p@v)>half[1]-m: return False
    return True
def best_x(cen,y):
    xs=np.arange(cen[0]-0.03,cen[0]+0.03,0.0005); ok=[x for x in xs if inside(cen,x,y)]
    return float(np.mean(ok)) if ok else None
c1=np.array([-0.0547,-0.1081]); c2=np.array([0.0393,-0.1341])
Z=0.4806; QS=[0.70711,0,0,0.70711]
P={}
ys=[-0.0875-0.002-0.0117]; ys+= [ys[0]-0.0254, ys[0]-0.0508]
from scipy.spatial.transform import Rotation as Rr
def q(yaw): return [round(float(t),5) for t in (Rr.from_euler("z",yaw)*Rr.from_euler("x",90,degrees=True)).as_quat()]
for i,y in zip((1,2,3),ys):
    for yw in np.radians([0,-4,-8,-12,-16]):
        YAW=float(yw); x=best_x(c1,y)
        if x is not None: break
    print("part",i,y,x,np.degrees(YAW)); P[f"part_{i}"]=[round(x,5),round(y,5),Z]+q(YAW)
YAW=0.0
xs=[P[f"part_{i}"][0] for i in (1,2,3)]+[-0.0555,-0.0607]
P["part_4"]=[round(float(np.mean(xs)),5), round(float(np.mean(ys+[-0.056,-0.0742])),5), 0.444+0.0722+0.0117+0.002, 0,0,0,1]
for i,y in ((5,c2[1]+0.016),(6,c2[1]-0.012)):
    x=best_x(c2,y); print("part",i,y,x); P[f"part_{i}"]=[round(x,5),round(y,5),Z]+QS
P["yellow_bin_tray"]=[0.1325,-0.1613,0.478,0,0,0,1]
json.dump({"poses":P,"joints":{},"mechanisms":{}},open(sys.argv[1],"w"),indent=1); print(json.dumps(P))
