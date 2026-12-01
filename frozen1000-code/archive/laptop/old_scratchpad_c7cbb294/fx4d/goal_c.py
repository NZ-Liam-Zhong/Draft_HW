import json,numpy as np
from scipy.spatial.transform import Rotation as Rr
G=json.load(open('goal_a.json'))
u=np.array([0.961,-0.276,0]);u/=np.linalg.norm(u); v=np.cross([0,0,1],u)   # v = z x u
c2=np.array([0.0393,-0.1341]); yaw=np.arctan2(u[1],u[0])
a=np.radians(8)
base=Rr.from_euler("z",yaw)*Rr.from_euler("x",90,degrees=True)   # standing, thin axis along +-v
for sgn in (1,-1):
    R=Rr.from_rotvec(sgn*a*u)*base; top=R.apply([0,0.036,0])
    if top@v>0: break
th=R.apply([0,0,1]); print("lean top v",round(top@v,4),"thin axis z",round(th[2],4))
for name,dv in (("part_5",0.066-(0.0117*np.cos(a)+0.036*np.sin(a))-0.001),("part_6",0.066-(0.0117*np.cos(a)+0.036*np.sin(a))-0.001-(0.0234/np.cos(a)+0.001))):
    p=c2+dv*v[:2]; z=0.444+0.036*np.cos(a)+0.0117*np.sin(a)+0.0005
    G["poses"][name]=[round(float(p[0]),5),round(float(p[1]),5),round(float(z),5)]+[round(float(t),5) for t in R.as_quat()]
    print(name,G["poses"][name])
json.dump(G,open('goal_c.json','w'),indent=1)
